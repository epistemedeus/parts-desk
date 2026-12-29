# OpenArm KER 2.0.0 | 1台目と2台目の見積もり

両腕のリーダーを1台として数えました。**発注前の確認点は、腕側の M2×8 の本数と、コントローラ側の M3 の長さです。** ロッド代は、1台目の余りを使うと2台合計で2,599円下がる試算です。

[English summary](#english-summary) · [Enactic の正本](https://drive.google.com/drive/folders/1ya1w0N8usQiRMLWSzRoTiGAqs4c1-ddp) · [配布版 2.0.0](https://github.com/enactic/openarm_hardware/releases/tag/2.0.0)

## ねじの位置を再確認する

部品表の `KER-OSHW!F57` は **8本**。一方、`OpenArm KER.STEP` には **10か所**に別々の軸があります。最も近い2本でも軸の中点は約4.95 mm 離れています。配布版と正本で、部品表と STEP の各ファイルの SHA-256 が一致しました。

| 対象 | 片側 | 鏡像側 | 合計 |
| --- | --- | --- | ---: |
| J3-J4 と ENC_HORN | NAUO 100, 101, 102 | 213, 214, 215 | 6 |
| J6-J7 と ENC_HOUSING | NAUO 126, 127 | 239, 240 | 4 |

取付穴から逆にたどっても同じ10か所です。どれも腕側にあるため、まとめ役の基板を替えることを理由に2本を差し引く根拠にはなりません。

別の確認点もあります。`F61` と `CoreS3_RS485` 側の4本（NAUO 191, 192, 193, 194）の部品名は M3×30 ですが、モデルの頭の座面から先端までは **20 mm** です。元の設計者に指定長と数量をご確認ください。ここで測ったのは公開モデルで、実機の長さや交換後の取付寸法は未確認です。

## 2本組のロッドを何組買うか

[銀一 1871](https://www.ginichi.com/shop/g/g163576/) と [銀一 1690](https://www.ginichi.com/shop/g/g163579/) の2026年12月29日表示価格です。いずれも税込、送料別、お取り寄せです。

| 品番 | 部品表 | 1台に使う本数 | 1組の価格 | 1台目 | 2台目の買い足し |
| --- | --- | ---: | ---: | ---: | ---: |
| SmallRig 1871 (100 mm) | F38 | 4 | 2,190円 | 2組 | 2組 |
| SmallRig 1690 (225 mm) | F51 | 1 | 2,599円 | 1組 | 0組 |
| ロッド代 | | | | **6,979円** | **4,380円** |

2台分の必要数は100 mm が8本、225 mm が2本です。1台分ずつ同じ内容で注文すると **13,958円**。長い方の余りを使えば **11,359円** です。見積書の数量が「本」か「組」かをご確認ください。

## 見積もりを変えて試す

[2台分の比較データ](rods.json) を保存し、[MachineRiver](https://machineriver.com/compare?from=parts-desk-ker) の **Import JSON** → **Load JSON file** → **Compare lists** で開きます。A は225 mm が2本余り、B は過不足なしです。B の225 mm を数量 `1`、単位 `pair` に変更すると、8本と1組が別々に表示され、組の本数を仕入先に確認するための質問が出ます。

## RP2350 版の見積もりで分けるもの

[非公式の試作案](https://github.com/NaohiroIIDA/OpenArm-KER-DEGO/blob/5d900bb914a6a97803bd5a9dfd5745e7d2c82dff/docs/controller.md#L182) は上流のバス基板を流用します。CoreS3 本体と M5_PCB の購入費は分けておくと、試作と次の1台を比べられます。[PCB1 の4穴](https://github.com/NaohiroIIDA/OpenArm-KER-DEGO/blob/5d900bb914a6a97803bd5a9dfd5745e7d2c82dff/hardware/pcb.md#L41) はまだ位置が未確定です。

[PCB1 の部品表](https://github.com/NaohiroIIDA/OpenArm-KER-DEGO/blob/5d900bb914a6a97803bd5a9dfd5745e7d2c82dff/hardware/schematic.md#L9-L37) で R16 と R17 を除いた実装予定は46点です。表面実装41点と挿入部品5点（H1、H2、J3、JP1、JP2 で計21ピン）を分けて見積もれます。例えば [H1、H2 用のソケット](https://www.lcsc.com/product-detail/C2832270.html) を5個支給し、1枚目に2個使うと3個余ります。2個以上を次の1枚に回せるか、実装先に聞いておくと追加購入の要否が分かります。

## English summary

The KER leader workbook lists eight M2×8 screws. The model places five on each arm. Four screws labeled M3×30 near the controller have a modeled length of 20 mm under the head. Ask for the intended length and count before placing an order.

For two leaders, count rods before pricing pairs. The first build leaves one 225 mm rod. Reusing it saves a pair on the second build at the prices above. [Open the comparison](https://machineriver.com/compare?from=parts-desk-ker) and import [rods.json](rods.json) to see both orders. Edit the second line of B to one pair and compare again. The supplier question now compares one pair with the two rods requested.

## Reproduce the measurements

Use Enactic's [published files](https://github.com/enactic/openarm_hardware/releases/tag/2.0.0) in the **OpenArm KER** directory. Save [locate.py](locate.py) and [evidence.json](evidence.json) beside the assembly. Run locally with Python 3.9 or later.

```sh
python3 -I -B locate.py "OpenArm KER.STEP" > measured.json
python3 -I -B -c 'import json; assert json.load(open("measured.json")) == json.load(open("evidence.json"))["geometry"]; print("Match")'
```

The reader checks this file's digest, expands the placements and measures cylindrical spans and end circles. Read `by_outer_diameter_and_span_mm` for distinct placements and `link_bores_2_4_mm` for a second count from the surrounding parts. The numbers after @ are STEP occurrence labels. A change to the source file requires fresh measurements.

Upstream design © 2025 Enactic, Inc., [CERN-OHL-S-2.0](https://github.com/enactic/openarm_hardware/blob/eefc9fa5509562e5e4d630db9a52027afdbc6af1/LICENSE.txt). The independent reader and measurements here use the upstream identifiers. Get the original design from Enactic.
