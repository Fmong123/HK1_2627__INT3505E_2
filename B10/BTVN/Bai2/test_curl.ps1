# Script kiểm thử 4 lớp bảo vệ bằng curl.exe (chạy khi app.py đang chạy ở port 5000)
$BASE = "http://127.0.0.1:5000"

Write-Host "`n=== 1. Không có token -> Kỳ vọng 401 + Security Headers (Talisman) ===" -ForegroundColor Cyan
curl.exe -i -X GET "$BASE/api/books"

Write-Host "`n=== 2. Đăng nhập lấy JWT hợp lệ (admin/admin123) -> Kỳ vọng 200 + Cache-Control: no-store ===" -ForegroundColor Cyan
$loginResp = curl.exe -s -X POST "$BASE/auth/login" -H "Content-Type: application/json" -d '{\"username\":\"admin\",\"password\":\"admin123\"}'
Write-Host $loginResp
$TOKEN = ($loginResp | ConvertFrom-Json).access_token

Write-Host "`n=== 3. Input Validation sai (price âm) -> Kỳ vọng 400 ===" -ForegroundColor Cyan
curl.exe -i -X POST "$BASE/api/books" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{\"title\":\"Clean Code\",\"author\":\"Robert Martin\",\"price\":-10}'

Write-Host "`n=== 4. CRUD với token + input hợp lệ -> Kỳ vọng 201, 200, 204 ===" -ForegroundColor Cyan
$created = curl.exe -s -X POST "$BASE/api/books" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{\"title\":\"Clean Code\",\"author\":\"Robert Martin\",\"price\":25}'
Write-Host "POST /api/books -> $created"
$BOOK_ID = ($created | ConvertFrom-Json).id

curl.exe -s -X GET "$BASE/api/books/$BOOK_ID" -H "Authorization: Bearer $TOKEN"
Write-Host ""
curl.exe -s -X PUT "$BASE/api/books/$BOOK_ID" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{\"title\":\"Clean Code 2nd\",\"author\":\"Robert Martin\",\"price\":30}'
Write-Host ""
curl.exe -i -X DELETE "$BASE/api/books/$BOOK_ID" -H "Authorization: Bearer $TOKEN"

Write-Host "`n=== 5. Rate Limiting (POST /api/books giới hạn 10/minute) -> Lần 10-12 kỳ vọng 429 ===" -ForegroundColor Cyan
1..12 | ForEach-Object {
  $code = curl.exe -s -o NUL -w "%{http_code}" -X POST "$BASE/api/books" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{\"title\":\"Test Book\",\"author\":\"Tester\",\"price\":10}'
  Write-Host "Request $_ -> HTTP $code"
}
