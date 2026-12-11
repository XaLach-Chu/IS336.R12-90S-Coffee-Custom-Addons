/**
 * Google Apps Script Receiver cho Task T29 (Hệ thống #2: Đồng bộ Odoo 17 -> Google Sheets)
 * Hướng dẫn: Extensions -> Apps Script -> dán mã này -> Deploy as Web App -> lấy URL dán vào GSHEET_WEBHOOK_URL.
 */
function doPost(e) {
  var data = JSON.parse(e.postData.contents);
  var ss = SpreadsheetApp.getActiveSpreadsheet();

  function writeTab(tabName, headers, rows) {
    var sheet = ss.getSheetByName(tabName) || ss.insertSheet(tabName);
    sheet.clear();
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold').setBackground('#4E342E').setFontColor('#FFFFFF');
    if (rows && rows.length > 0) {
      sheet.getRange(2, 1, rows.length, headers.length).setValues(rows);
    }
    sheet.autoResizeColumns(1, headers.length);
  }

  writeTab('KPI_TongQuan', ['Chỉ số quản trị (KPI)', 'Giá trị thực tế', 'Ghi chú'], data.kpi);
  writeTab('DoanhThu_TheoThang', ['Tháng', 'Doanh thu chưa thuế (VNĐ)'], data.monthly_revenue);
  writeTab('TonKho_HienTai', ['Mã SKU', 'Tên sản phẩm', 'Vị trí kho', 'ĐVT', 'Tồn thực tế', 'Khả dụng'], data.inventory);
  writeTab('MeRang_QC', ['Mã lô', 'Thành phẩm', 'Vùng nguyên liệu', 'Nhân xanh (kg)', 'Sau rang (kg)', 'Hao hụt (%)', 'Điểm SCA', 'Hạng QC', 'Trạng thái'], data.roast_batches);

  return ContentService.createTextOutput(JSON.stringify({ok: true, synced_at: data.synced_at}))
    .setMimeType(ContentService.MimeType.JSON);
}
