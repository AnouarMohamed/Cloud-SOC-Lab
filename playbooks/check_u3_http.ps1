param(
    [ValidateRange(6, 300)]
    [int]$DurationSeconds = 180
)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne 'PC-USER') {
    throw 'Run this containment probe on PC-USER.'
}

$client = [System.Net.Sockets.TcpClient]::new()
$replies = 0
try {
    $connection = $client.ConnectAsync('172.16.20.10', 80)
    if (!$connection.Wait(5000)) { throw 'Initial connection timed out.' }
    $stream = $client.GetStream()
    $stream.ReadTimeout = 5000
    $stream.WriteTimeout = 5000
    $reader = [System.IO.StreamReader]::new($stream, [Text.Encoding]::ASCII)
    $request = [Text.Encoding]::ASCII.GetBytes(
        "GET /healthz HTTP/1.1`r`nHost: 172.16.20.10`r`nConnection: keep-alive`r`n`r`n"
    )
    $elapsed = [System.Diagnostics.Stopwatch]::StartNew()
    while ($elapsed.Elapsed.TotalSeconds -lt $DurationSeconds) {
        $stream.Write($request, 0, $request.Length)
        $status = $reader.ReadLine()
        if ($null -eq $status) {
            throw [System.IO.EndOfStreamException]::new('Peer closed the HTTP stream.')
        }
        if ($status -notmatch '^HTTP/1\.1 200 ') { throw 'Unexpected HTTP status.' }
        $length = $null
        while ($true) {
            $header = $reader.ReadLine()
            if ($null -eq $header) {
                throw [System.IO.EndOfStreamException]::new('Incomplete HTTP headers.')
            }
            if ($header -eq '') { break }
            if ($header -match '^Content-Length: ([0-9]+)$') { $length = [int]$Matches[1] }
            if ($header -match '^Connection: close$') { throw 'The health endpoint disabled keep-alive.' }
        }
        if ($null -eq $length -or $length -lt 2 -or $length -gt 8) { throw 'Unexpected health response size.' }
        $body = [char[]]::new($length)
        if ($reader.ReadBlock($body, 0, $length) -ne $length) {
            throw [System.IO.EndOfStreamException]::new('Incomplete HTTP response body.')
        }
        if ((-join $body).Trim() -ne 'ok') { throw 'Unexpected health response body.' }
        $replies++
        "$([DateTime]::UtcNow.ToString('o')) HTTP 200 on the same socket, reply $replies"
        Start-Sleep -Seconds 3
    }
} catch {
    if ($replies -ge 2 -and ($_.Exception -is [System.IO.IOException] -or
        $_.Exception.InnerException -is [System.IO.IOException])) {
        "$([DateTime]::UtcNow.ToString('o')) Established health stream stopped after $replies replies"
        exit 0
    }
    throw
} finally {
    $client.Dispose()
}
