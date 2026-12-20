# Giấu tin trong ảnh số trên miền biến đổi

## I. Introduction and Theoretical Background

Giấu tin trong ảnh số nhúng một tải dữ liệu (*payload*) vào ảnh mang (*cover*) để tạo ảnh giấu tin (*stego*). Bài này khảo sát mức sai khác của ảnh sau khi nhúng, khả năng lấy lại tải sau khi ảnh được mã hóa JPEG và khả năng phân biệt ảnh mang với ảnh giấu tin.

Quy trình gồm ảnh mang và tải đầu vào, thuật toán nhúng, ảnh stego, kênh xử lý ảnh và thuật toán trích. DCT biểu diễn nội dung theo thành phần tần số của từng khối ảnh, DWT phân tách ảnh thành các dải xấp xỉ và chi tiết, còn DFT biểu diễn ảnh bằng các hệ số tần số phức. QIM biểu diễn hai giá trị bit bằng hai tập mức lượng tử. Phép trích đọc lại tập mức tương ứng của hệ số.

## II. Steganography Methods and Implementation

| Phương pháp | Cách cài đặt trong bài |
| --- | --- |
| DCT–QIM | DCT trên khối 8 × 8, áp dụng QIM lên một số hệ số AC, rồi dùng DCT ngược để dựng ảnh. |
| DWT–QIM | DWT Haar một mức, áp dụng QIM trên dải chi tiết chéo HH, rồi dùng DWT ngược. |
| DFT–QIM | DFT hai chiều trên toàn ảnh, áp dụng QIM lên phần thực của các hệ số ở dải tần trung bình và cập nhật cặp liên hợp trước khi biến đổi ngược. |
| F5 | Gọi `f5stegojs` 0.1.2 để nhúng và trích ngay trên tệp JPEG. |

Nhóm dùng ba cấu hình **DCT–QIM, DWT–QIM và DFT–QIM** tự cài trong Python, với cùng bước lượng tử bằng 8. **F5** là phương pháp đối chứng chạy qua thư viện. Ba cấu hình QIM dùng ảnh mang PNG, còn F5 dùng ảnh mang JPEG Q = 95 được tạo từ cùng ảnh nguồn. [Mã cài đặt](benchmark.py)

## III. Evaluation and Comparison

### 3.1. Phương pháp đo

Thí nghiệm dùng bốn ảnh xám 512 × 512 (`camera`, `brick`, `grass`, `gravel`) và ba tải 164, 328, 655 byte, xấp xỉ 0,005, 0,010 và 0,020 bit/pixel. Bốn phương pháp tạo tổng cộng 48 ảnh stego. Mỗi ảnh được trích tải trực tiếp và trích lại sau khi giải mã rồi lưu JPEG tại Q = 90, 75 và 50, cho tổng cộng 192 lượt trích.

| Chỉ số | Cách đo |
| --- | --- |
| MSE | Lấy trung bình bình phương sai khác pixel giữa ảnh mang và ảnh stego trước xử lý JPEG. |
| PSNR (dB) | Tính `10 × log₁₀(255² / MSE)` trên cùng cặp ảnh xám 8 bit. |
| SSIM | Tính độ tương đồng cấu trúc giữa ảnh mang và ảnh stego trước xử lý JPEG. |
| BER (%) | Đếm số bit trích sai, chia cho số bit gốc, rồi nhân 100. Tính trên các lượt trích đúng độ dài và báo cáo số mẫu hợp lệ. |
| Khôi phục nguyên vẹn | Chia số lượt trích đúng toàn bộ tải cho tổng số lượt thử, tính cả ca trích thất bại hoặc sai độ dài. |
| ROC-AUC | Dùng hồi quy logistic trên đặc trưng sai phân pixel để chấm điểm ảnh gốc và ảnh stego. Chia 100 ảnh nguồn DIV2K thành 5 fold theo ảnh nguồn, tính AUC trên từng fold kiểm thử rồi lấy trung bình. |

### 3.2. Ảnh trước và sau khi nhúng

Bảng dùng ảnh `camera` và tải 328 byte để minh họa ba trạng thái. MSE, PSNR và SSIM lấy từ hai cột ảnh đầu tiên. Cột cuối dùng để trích tải và đo BER sau xử lý. [Số đo từng ảnh](metric-run/measurements.csv)

| Phương pháp | Ảnh mang trước nhúng | Ảnh stego sau nhúng | Ảnh stego sau JPEG Q = 75 |
| --- | --- | --- | --- |
| DCT–QIM | ![Camera PNG trước nhúng](metric-run/covers/camera.png) | ![Camera sau DCT–QIM](metric-run/samples/camera-0.010-DCT-QIM/stego.png) | ![DCT–QIM sau JPEG Q75](metric-run/samples/camera-0.010-DCT-QIM/jpeg-75.jpg) |
| DWT–QIM | ![Camera PNG trước nhúng](metric-run/covers/camera.png) | ![Camera sau DWT–QIM](metric-run/samples/camera-0.010-DWT-QIM/stego.png) | ![DWT–QIM sau JPEG Q75](metric-run/samples/camera-0.010-DWT-QIM/jpeg-75.jpg) |
| DFT–QIM | ![Camera PNG trước nhúng](metric-run/covers/camera.png) | ![Camera sau DFT–QIM](metric-run/samples/camera-0.010-DFT-QIM/stego.png) | ![DFT–QIM sau JPEG Q75](metric-run/samples/camera-0.010-DFT-QIM/jpeg-75.jpg) |
| F5 | ![Camera JPEG Q95 trước nhúng](metric-run/covers/camera-q95.jpg) | ![Camera sau F5](metric-run/samples/camera-0.010-F5/stego.jpg) | ![F5 sau JPEG Q75](metric-run/samples/camera-0.010-F5/jpeg-75.jpg) |

### 3.3. Kết quả so sánh

So sánh tại tải **328 byte**. Chất lượng ảnh là trung bình trên bốn cặp ảnh mang và ảnh stego. [Số liệu tổng hợp](metric-run/summary.csv)

| Phương pháp | MSE | PSNR (dB) | SSIM | Khôi phục trước nén | BER sau Q = 75 | Mẫu BER hợp lệ sau Q = 75 | Khôi phục sau Q = 75 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DCT–QIM | 0,2576 | 54,03 | 0,99855 | 4/4 | 5,06% | 4/4 | 0/4 |
| DWT–QIM | 0,2476 | 54,22 | 0,99851 | 4/4 | 49,50% | 4/4 | 0/4 |
| DFT–QIM | 0,5190 | 50,98 | 0,99729 | 4/4 | 24,09% | 4/4 | 0/4 |
| F5 | 0,0626 | 60,32 | 0,99985 | 4/4 | — | 0/4 | 0/4 |

Ở Q = 75, bốn lượt trích F5 đều trả tải sai độ dài nên ô BER để trống. Ở cùng tải, DCT–QIM có BER 0,18% và khôi phục nguyên vẹn 1/4 ảnh tại Q = 90. Tại Q = 50, DFT–QIM có BER 38,45%, thấp hơn DCT–QIM (47,96%). [Kết quả theo mức nén](metric-run/summary.csv)

Trên 100 ảnh DIV2K và tải 328 byte, ROC-AUC trước nén lần lượt là 0,741 (DCT–QIM), 0,840 (DWT–QIM), 0,892 (DFT–QIM) và 0,509 (F5). Các giá trị này dùng cùng cách chia fold và cùng bộ phân loại sai phân pixel, với ảnh mang PNG cho QIM và JPEG Q = 95 cho F5. [Kết quả phát hiện](detection-run/summary.csv) · [Nguồn ảnh DIV2K](https://data.vision.ee.ethz.ch/cvl/DIV2K/)

## IV. Conclusion

Cả 48 ảnh stego cho phép trích đúng toàn bộ tải khi đọc trực tiếp. Sau xử lý JPEG, khả năng khôi phục phụ thuộc vào phương pháp và mức chất lượng JPEG. Ở tải 328 byte và Q = 75, DCT–QIM có BER thấp nhất trong ba cấu hình QIM, nhưng cả bốn phương pháp đều đạt 0/4 ảnh khôi phục nguyên vẹn. Với bộ phát hiện thử nghiệm trên DIV2K ở cùng mức tải, F5 đạt ROC-AUC gần mốc phân hạng ngẫu nhiên 0,5. Kết luận gắn với nguồn ảnh, cấu hình nhúng, bộ mã hóa JPEG và bộ phân loại đã dùng.

## Phụ lục. Các bước chạy trên Windows

### 1. Kiểm tra công cụ

```powershell
Set-Location 'E:\HUST\DFIR'
uv --version
node --version
npm.cmd --version
```

Lần đầu cần kết nối mạng để `uv` và `npm` tải các thư viện. `uv` sẽ chọn hoặc tải Python 3.12 theo cấu hình script.

### 2. Chạy phép đo chất lượng ảnh và độ bền

```powershell
$runId = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$metricDir = ".\stego-lab\metric-$runId"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\stego-lab\run-pilot.ps1 -OutputDirectory $metricDir
```

Lệnh cài `f5stegojs` và chạy đủ bốn phương pháp. Khi hoàn thành, terminal in `Wrote 192 measurements`. `covers/` chứa ảnh mang, `samples/` chứa ảnh stego, ảnh JPEG sau xử lý và tải trích. `measurements.csv` chứa số đo từng lượt, `summary.csv` chứa số đo gộp.

### 3. Kiểm tra số liệu và mở ảnh mẫu

```powershell
Import-Csv (Join-Path $metricDir 'summary.csv') |
    Where-Object { $_.target_bpp -eq '0.01' -and $_.channel -eq 'JPEG-75' } |
    Format-Table method, n_images, n_ber_valid, mean_ber_when_valid, n_exact_recovery

Invoke-Item (Join-Path $metricDir 'covers\camera.png')
Invoke-Item (Join-Path $metricDir 'samples\camera-0.010-DCT-QIM\stego.png')
Invoke-Item (Join-Path $metricDir 'samples\camera-0.010-DCT-QIM\jpeg-75.jpg')
```

CSV ghi BER từ 0 đến 1. Ví dụ, `0.05059` tương ứng `5,06%`.

### 4. Chạy phép đo ROC-AUC

Lệnh đầu tải tập DIV2K validation HR khoảng 428 MiB. Dùng lại tệp ZIP nếu đã tải. Bước 2 chuẩn bị sẵn công cụ F5.

```powershell
$div2kZip = Join-Path $env:TEMP 'DFIR-DIV2K-valid-HR.zip'
if (-not (Test-Path -LiteralPath $div2kZip)) {
    curl.exe --fail --location --output $div2kZip 'https://data.vision.ee.ethz.ch/cvl/DIV2K/DIV2K_valid_HR.zip'
    if ($LASTEXITCODE -ne 0) { throw 'Không tải được DIV2K.' }
}
$f5Cli = Join-Path $env:TEMP 'hust-dfir-f5stegojs-012/node_modules/f5stegojs/bin/f5stego'
$detectDir = ".\stego-lab\detect-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"
uv run --python 3.12 .\stego-lab\detectability.py $div2kZip $detectDir --f5-cli $f5Cli
Import-Csv (Join-Path $detectDir 'summary.csv') |
    Format-Table method, target_bpp, n_pairs, mean_roc_auc, sd_roc_auc
```

Lần chạy đầy đủ in `Evaluated 100 source images and wrote 12 conditions`. `predictions.csv` chứa điểm từng cặp ảnh, còn `folds.csv` chứa AUC từng fold. [Chi tiết thí nghiệm](README.md)
