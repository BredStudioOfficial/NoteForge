"""Real, network-free acceptance probe, also runnable inside the Windows executable."""

import ctypes
import gc
import json
import os
import sys
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

import mido
import numpy as np
import onnxruntime as ort

from noteforge import __version__
from noteforge.core import DrumEvent, MusicalGrid
from noteforge.export import export_midi, export_musicxml
from noteforge.models import is_packaged, resource_root, sha256_file
from noteforge.projects import Project, ProjectRepository
from noteforge.rhythm import quantize
from noteforge.transcription import OafDrumTranscriber


def host_executable():
    if os.name == "nt":
        buffer = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetModuleFileNameW(None, buffer, len(buffer))
        if not length or length >= len(buffer):
            raise OSError("Cannot determine the actual process image")
        return str(Path(buffer.value).resolve())
    return sys.executable


def run(output, model_path, separator_directory=None):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)

    def reject_network(event, _arguments):
        if event in ("socket.connect", "socket.getaddrinfo", "urllib.Request"):
            raise RuntimeError("Network access is forbidden during the package self-test")

    sys.addaudithook(reject_network)
    # This authored fixture checks inference and dependency loading, not model accuracy.
    source = output / "silence.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(44100 * 2))
    signal = np.arange(32, dtype=np.float64)
    if not np.allclose(np.fft.irfft(np.fft.rfft(signal)), signal):
        raise RuntimeError("NumPy FFT roundtrip failed")
    transcriber = OafDrumTranscriber(model_path, threads=2)
    events, probabilities, _velocities, seconds = transcriber.transcribe(source)
    if events or not np.isfinite(probabilities).all():
        raise RuntimeError("Silence inference failed")
    if transcriber.session.get_providers() != ["CPUExecutionProvider"]:
        raise RuntimeError("Package must use the CPU provider")
    # Independent authored export fixture, clearly separate from the model result above.
    fixture = [DrumEvent(0.125, "kick", 36, 90), DrumEvent(0.625, "snare", 38, 70)]
    grid = MusicalGrid(120, offset_seconds=0.125)
    snapped = quantize(fixture, grid, 16)
    midi, xml = output / "export-fixture.mid", output / "export-fixture.musicxml"
    export_midi(snapped, midi, grid, True, 1)
    export_musicxml(snapped, xml, grid, 1)
    notes = [m for track in mido.MidiFile(midi).tracks for m in track
             if m.type == "note_on" and m.velocity > 0]
    if len(notes) != 2 or any(note.channel != 9 for note in notes):
        raise RuntimeError("MIDI export roundtrip failed")
    if len(ET.parse(xml).findall(".//unpitched")) != 2:
        raise RuntimeError("MusicXML export roundtrip failed")
    project = Project(str(source), sha256_file(source), grid, events, fixture, snapped, 1)
    repository = ProjectRepository()
    repository.save(project, output / "project.nforge")
    if repository.load(output / "project.nforge") != project:
        raise RuntimeError("SQLite project roundtrip failed")
    from noteforge.studio import Studio

    app = Studio()
    try:
        app.withdraw()
        app.update()
        tk_version = app.tk.call("info", "patchlevel")
    finally:
        app.destroy()
        app = None
        gc.collect()
    separation = None
    if separator_directory:
        from noteforge.separation import SpleeterSeparator

        stereo = output / "stereo-silence.wav"
        with wave.open(str(stereo), "wb") as audio:
            audio.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            audio.writeframes(bytes(4410 * 4))
        separation = SpleeterSeparator(separator_directory, threads=2).separate(
            stereo, output / "stems",
        )
        if separation["max_reconstruction_error"] > 1e-6:
            raise RuntimeError("Stem reconstruction failed")
    report = {
        "version": __version__, "packaged": is_packaged(),
        "executable": host_executable(), "python_executable": sys.executable,
        "resources": str(resource_root()),
        "python": sys.version, "numpy": np.__version__, "onnxruntime": ort.__version__,
        "tk": tk_version, "providers": transcriber.session.get_providers(),
        "python_network_blocked": True, "oaf_events_on_silence": len(events),
        "oaf_inference_seconds": seconds, "model_sha256": sha256_file(model_path),
        "authored_export_fixture_events": len(fixture), "sqlite_roundtrip": True,
        "gui_initialized": True, "separation": separation,
    }
    (output / "self-test.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    return report
