# Lista dispositivos de controle de jogo presentes (inclusive desabilitados) com dados do pai, em JSON.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$pat = 'game controller|controlador de jogo|gamepad|xinput|joystick|controller|dualsense|dualshock|pro controller'
$devs = @(Get-PnpDevice -PresentOnly | Where-Object {
    $_.Class -in @('XnaComposite', 'XboxComposite') -or
    ($_.Class -eq 'HIDClass' -and $_.FriendlyName -match $pat) -or
    ($_.Class -eq 'System' -and $_.FriendlyName -match 'virtual gamepad|gamepad emulation|gamepad bus|vigem') -or
    ($_.Class -eq 'Bluetooth' -and $_.FriendlyName -match 'controller|gamepad|dualsense|dualshock')
})
if ($devs.Count -eq 0) { '[]'; exit }
$keys = 'DEVPKEY_Device_Parent', 'DEVPKEY_Device_BusReportedDeviceDesc', 'DEVPKEY_Device_LastArrivalDate', 'DEVPKEY_Device_ProblemCode'
$props = @{}
$devs | Get-PnpDeviceProperty -KeyName $keys | ForEach-Object {
    if (-not $props[$_.InstanceId]) { $props[$_.InstanceId] = @{} }
    $props[$_.InstanceId][$_.KeyName] = $_.Data
}
$parentIds = @($props.Values | ForEach-Object { $_['DEVPKEY_Device_Parent'] } | Where-Object { $_ } | Select-Object -Unique)
$parents = @{}
if ($parentIds.Count) {
    Get-PnpDevice -InstanceId $parentIds | ForEach-Object { $parents[$_.InstanceId] = $_ }
    # nome "de fábrica" do pai (ex.: 'Razer Huntsman V2 Analog', 'Flydigi APEX5 Wireless')
    $parents.Values | Get-PnpDeviceProperty -KeyName 'DEVPKEY_Device_BusReportedDeviceDesc' | ForEach-Object {
        $parents[$_.InstanceId] | Add-Member -NotePropertyName BusDesc -NotePropertyValue $_.Data -Force
    }
}
$out = foreach ($d in $devs) {
    $p = $props[$d.InstanceId]; $par = $parents[$p['DEVPKEY_Device_Parent']]
    [pscustomobject]@{
        InstanceId = $d.InstanceId; Name = $d.FriendlyName; Class = $d.Class; Status = "$($d.Status)"
        Problem = $p['DEVPKEY_Device_ProblemCode']; BusDesc = $p['DEVPKEY_Device_BusReportedDeviceDesc']
        LastArrival = if ($p['DEVPKEY_Device_LastArrivalDate']) { $p['DEVPKEY_Device_LastArrivalDate'].ToString('s') } else { $null }
        ParentId = $p['DEVPKEY_Device_Parent']; ParentName = $par.FriendlyName; ParentBusDesc = $par.BusDesc
    }
}
@($out) | ConvertTo-Json -Depth 3 -Compress
