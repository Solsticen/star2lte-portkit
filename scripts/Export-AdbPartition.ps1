param(
    [Parameter(Mandatory=$true)][string]$Serial,
    [Parameter(Mandatory=$true)][ValidateSet('SM-G965F','SM-G965N')][string]$Model,
    [Parameter(Mandatory=$true)][ValidateSet('BOOT','SYSTEM','VENDOR','ODM','EFS','RECOVERY')][string]$Partition,
    [Parameter(Mandatory=$true)][string]$Destination
)
$ErrorActionPreference='Stop'
$adb=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../work/platform-tools-35.0.2/platform-tools/adb.exe'))
$actual=(& $adb -s $Serial shell getprop ro.boot.em.model).Trim()
if($actual -ne $Model){throw "Model mismatch: $actual"}
$remote='/dev/block/platform/11120000.ufs/by-name/'+$Partition
[long]$size=(& $adb -s $Serial shell blockdev --getsize64 $remote).Trim()
if($size -le 0 -or $size % 1048576 -ne 0){throw "Unexpected partition size $size"}
$full=[IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($full))|Out-Null
$chunkSize=64MB
$done=if(Test-Path -LiteralPath $full){(Get-Item -LiteralPath $full).Length}else{0L}
if($done -gt $size -or $done % $chunkSize -ne 0 -and $done -ne $size){throw "Invalid resume length $done"}
while($done -lt $size){
    $count=[Math]::Min([long]$chunkSize,[long]($size-$done))/1048576
    $skip=$done/1048576
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$adb
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    foreach($arg in @('-s',$Serial,'exec-out','sh','-c',"dd if=$remote bs=1048576 skip=$skip count=$count 2>/dev/null")){$info.ArgumentList.Add($arg)}
    $process=[Diagnostics.Process]::new()
    $process.StartInfo=$info
    $stream=[IO.File]::Open($full,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    $stream.Position=$done
    try{
        [void]$process.Start()
        $stderr=$process.StandardError.ReadToEndAsync()
        $process.StandardOutput.BaseStream.CopyTo($stream)
        $process.WaitForExit()
        $expected=$done+$count*1048576
        if($process.ExitCode -ne 0 -or $stream.Length -ne $expected){
            $stream.SetLength($done)
            throw "Transfer stopped at $done : $($stderr.Result)"
        }
        $stream.Flush($true)
        $done=$expected
    }finally{$stream.Dispose();$process.Dispose()}
    if($done % 512MB -eq 0 -or $done -eq $size){Write-Output "$Partition $done/$size"}
}
$hash=(Get-FileHash -Algorithm SHA256 -LiteralPath $full).Hash.ToLowerInvariant()
[ordered]@{serial=$Serial;model=$Model;partition=$Partition;size=$size;sha256=$hash;file=$full}|
    ConvertTo-Json|Set-Content -Encoding utf8 -LiteralPath ($full+'.json')
Write-Output "$Partition VERIFIED_LOCAL $size $hash"
