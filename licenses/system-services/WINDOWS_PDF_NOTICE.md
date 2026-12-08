# Windows PDF system service

NoteForge calls Windows.Data.Pdf through the Windows Runtime API to rasterize
PDF pages. The API is supplied by the user's licensed Windows 10/11 installation
(minimum API contract Windows 10 build 10240). No Microsoft PDF renderer binary,
Windows image, SDK, WinRT projection package, font or third-party PDF library is
redistributed by NoteForge. The bridge script and Python adapter are Bred Studio
code. Using the API does not change the license of NoteForge.

Windows PowerShell and System.Runtime.WindowsRuntime are used as OS-provided
interop services. They are not downloaded or installed by this implementation;
execution policy and other system security settings are not changed. The process
is started without a console and receives filenames as encoded JSON data.

This notice does not grant a license to Windows. The existing Windows license
continues to govern the OS components. There is no separate per-call service or
paid API involved. A missing or policy-disabled system service must be reported
as an unsupported/repair condition, not silently installed or bypassed.

API availability and contract:
https://learn.microsoft.com/en-us/uwp/api/windows.data.pdf.pdfdocument

Calling Windows Runtime APIs from desktop applications:
https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/desktop-to-uwp-enhance
