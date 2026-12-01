$ErrorActionPreference = 'Stop'
$reportRoot = Split-Path $PSScriptRoot -Parent
$reportPath = Join-Path $reportRoot 'FeedbackOps_Detailed_Project_Report.docx'
$qaPath = Join-Path $PSScriptRoot 'detailed_report_qa'
$pdfPath = Join-Path $qaPath 'FeedbackOps_Detailed_Project_Report.pdf'
$wordInstance = $null
$wordDocument = $null
try {
    $wordInstance = New-Object -ComObject Word.Application
    $wordInstance.Visible = $false
    $wordInstance.DisplayAlerts = 0
    $wordDocument = $wordInstance.Documents.Open($reportPath, $false, $false)
    $wordDocument.Fields.Update() | Out-Null
    foreach ($contents in $wordDocument.TablesOfContents) { $contents.Update() }
    $wordDocument.Repaginate()
    $wordDocument.Fields.Update() | Out-Null
    $wordDocument.Save()
    $wordDocument.ExportAsFixedFormat($pdfPath, 17)
    Write-Output "Rendered $pdfPath"
} finally {
    if ($null -ne $wordDocument) { $wordDocument.Close(0) }
    if ($null -ne $wordInstance) { $wordInstance.Quit() }
}
