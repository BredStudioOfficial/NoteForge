# First-party bridge to the PDF renderer supplied by Windows 10/11.
# No downloaded script, command line interpolation or execution-policy change.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
    $null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType=WindowsRuntime]
    $null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
    $null = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType=WindowsRuntime]
    $operationMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    $actionMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and !$_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
    } | Select-Object -First 1
    function Wait-Operation($Operation, [Type]$ResultType) {
        $task = $operationMethod.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
        return $task.GetAwaiter().GetResult()
    }
    $request = $env:NOTEFORGE_PDF_REQUEST | ConvertFrom-Json
    $file = Wait-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($request.source)) ([Windows.Storage.StorageFile])
    $pdf = Wait-Operation ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
    $result = @{ pages = [int]$pdf.PageCount }
    if ($request.destination) {
        if ($request.page -lt 0 -or $request.page -ge $pdf.PageCount) { throw 'Invalid PDF page' }
        if ($request.width -lt 128 -or $request.width -gt 4096) { throw 'Invalid render width' }
        $page = $pdf.GetPage([uint32]$request.page)
        $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
        $options = New-Object Windows.Data.Pdf.PdfPageRenderOptions
        $options.DestinationWidth = [uint32]$request.width
        try {
            $task = $actionMethod.Invoke($null, @($page.RenderToStreamAsync($stream, $options)))
            $null = $task.GetAwaiter().GetResult()
            $reader = New-Object Windows.Storage.Streams.DataReader($stream.GetInputStreamAt(0))
            try {
                $null = Wait-Operation ($reader.LoadAsync([uint32]$stream.Size)) ([uint32])
                $buffer = New-Object byte[] ([int]$stream.Size)
                $reader.ReadBytes($buffer)
                [IO.File]::WriteAllBytes($request.destination, $buffer)
            } finally { $reader.Dispose() }
            $result.page = [int]$request.page
            $result.width = [int]$request.width
            $result.height = [int][Math]::Round($request.width * $page.Size.Height / $page.Size.Width)
        } finally { $stream.Dispose(); $page.Dispose() }
    }
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    $result | ConvertTo-Json -Compress
} catch {
    [Console]::Error.WriteLine($_.Exception.ToString())
    exit 1
}
