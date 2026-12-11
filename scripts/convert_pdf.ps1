$docx = 'E:\claude-lab\placitrack\report\PlaciTrack_Mini_Project_Report.docx'
$pdf  = 'E:\claude-lab\placitrack\report\PlaciTrack_Mini_Project_Report.pdf'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open($docx)
$d.Repaginate()
$d.Fields.Update() | Out-Null
foreach ($s in $d.Sections) {
    try { $s.Headers.Item(1).Range.Fields.Update() | Out-Null } catch {}
    try { $s.Footers.Item(1).Range.Fields.Update() | Out-Null } catch {}
}
$d.Repaginate()
Write-Output ("pages=" + $d.ComputeStatistics(2))
$d.Save()
$d.ExportAsFixedFormat($pdf, 17)
$d.Close($false)
$w.Quit()
Write-Output "converted"
