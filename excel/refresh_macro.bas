' Import: Alt+F11 > File > Import File. Save the workbook as .xlsm.
' Loads the two input CSVs into the data tabs and recalculates.
Sub RefreshPack()
    Dim root As String
    root = ThisWorkbook.Path & "\..\data\input\"
    LoadCsv root & "risk_system.csv", "Risk_Data"
    LoadCsv root & "finance_ledger.csv", "Ledger_Data"
    Application.CalculateFull
    MsgBox "Pack refreshed. Review Exceptions, then complete the QA_Checklist."
End Sub

Private Sub LoadCsv(path As String, tabName As String)
    Dim src As Workbook, data As Range, ws As Worksheet
    Set ws = ThisWorkbook.Worksheets(tabName)
    Set src = Workbooks.Open(path)
    Set data = src.Worksheets(1).UsedRange
    ws.Range("A2:E500").ClearContents
    ws.Range("A2").Resize(data.Rows.Count - 1, 5).Value = data.Offset(1, 0).Resize(data.Rows.Count - 1, 5).Value
    If tabName = "Ledger_Data" Then
        ws.Range("F2:F500").ClearContents
        ws.Range("F2").Resize(data.Rows.Count - 1, 1).Formula = "=UPPER(TRIM(B2))"
    End If
    src.Close SaveChanges:=False
End Sub
' Note: Reconciliation covers the 12 tickers in the sample. Add rows there if you add stocks.
