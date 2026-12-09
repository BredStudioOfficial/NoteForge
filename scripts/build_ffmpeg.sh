#!/usr/bin/env bash
set -euo pipefail
cd "$(cygpath -u "$NOTEFORGE_FFMPEG_SOURCE")"
prefix="$(cygpath -u "$NOTEFORGE_FFMPEG_OUTPUT")"
printf '%s\n' '#include <ctype.h>' '#include <windows.h>' \
  'int main(void) { return isalpha(65) ? 0 : 1; }' > ../msvc-environment-test.c
cl.exe -nologo -MD -c ../msvc-environment-test.c -Fo../msvc-environment-test.obj
./configure --toolchain=msvc --arch=x86_64 --target-os=win32 \
  --prefix="$prefix" --disable-everything --disable-autodetect --disable-network \
  --disable-gpl --disable-nonfree --disable-version3 --disable-x86asm \
  --disable-inline-asm --disable-doc --disable-debug --disable-avdevice \
  --disable-swscale --disable-ffplay --enable-shared --disable-static \
  --extra-cflags=-MD --enable-ffmpeg --enable-ffprobe \
  --enable-protocol=file --enable-demuxer=wav,mp3,flac,mov,ogg,aac \
  --enable-decoder=pcm_u8,pcm_s16le,pcm_s24le,pcm_s32le,pcm_f32le,pcm_f64le,mp3,mp3float,flac,aac,alac,vorbis,opus \
  --enable-parser=mpegaudio,flac,aac,vorbis,opus \
  --enable-filter=aresample,aformat,anull \
  --enable-encoder=pcm_s16le --enable-muxer=wav
makecmd="$(cygpath -u "$NOTEFORGE_MAKE")"
"$makecmd" -j4
"$makecmd" install
