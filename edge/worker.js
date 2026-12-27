const CACHE = {"dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","dated":"2026-12-26","examples":["ST-3215-C044","ST-3215-C046","DM-J4340P-2EC","DM-J4340-2EC","so101","openarm"],"aliases":{"ST-3215-C044":"ST-3215-C044","STS3215-C044":"ST-3215-C044","C044":"ST-3215-C044","ST-3215-C046":"ST-3215-C046","STS3215-C046":"ST-3215-C046","C046":"ST-3215-C046","DM-J4340P-2EC":"DM-J4340P-2EC","J4340P":"DM-J4340P-2EC","J3":"DM-J4340P-2EC","DM-J4340-2EC":"DM-J4340-2EC","J4340":"DM-J4340-2EC","J4":"DM-J4340-2EC","SO101":"so101","SO-101":"so101","OPENARM":"openarm","OPENARM-2.0":"openarm","OPENARM2":"openarm"},"catalogs":{"so101":{"ok":true,"catalog":"so101","title":"SO101 leader servos","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","decision":"ask_supplier","question":{"en":"The SO101 leader list asks for two ST-3215-C044 at 7.4 V with 1/191 gear and three ST-3215-C046 at 7.4 V with 1/147 gear. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque. Which ratio and stall-torque row are printed on the units you would ship?","zh":"SO101 主动臂清单需要两只 ST-3215-C044（7.4 V，减速比 1/191）和三只 ST-3215-C046（7.4 V，减速比 1/147）。一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。两份公开的 C044 规格书堵转扭矩不一致。请确认拟发货实物上的减速比，以及所依据规格书中的堵转扭矩。"},"distinctions":[{"field":"sku_suffix","status":"distinct","detail":"C044 and C046 stay separate SKUs. The project list assigns 1/191 to C044 and 1/147 to C046."},{"field":"c046_ratio","status":"disagree","detail":"Akizuki C046 cover prints 1:191. The same file table and the Seeed C046 sheet print 1/147. Ask the supplier which ratio is printed on the units to ship."},{"field":"c044_torque","status":"disagree","detail":"Akizuki C044 sheet prints 7.4 V stall 16 kg.cm and rated 5.2 kg.cm. Seeed C044 sheet prints 7.4 V stall 27.4 kg.cm and rated 9 kg.cm."},{"field":"c044_ratio","status":"agree","detail":"Both public C044 sheets print 1:191 on the cover and 1/191 in the table."}],"parts":[{"ok":true,"part_id":"ST-3215-C044","sku":"ST-3215-C044","catalog":"so101","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"SO101 leader arm","qty_on_project_list":2,"voltage_v":7.4,"revision":"unknown","ratio":{"status":"agree","value":"1/191","project_claim":"1/191","readings":[{"source_id":"c044-akizuki","cover":"1/191","table":"1/191"},{"source_id":"c044-seeed","cover":"1/191","table":"1/191"}]},"mass_g":55,"mass_note":"Public sheets print 55+/-1 g.","torque":{"status":"disagree","unit_original":"kg.cm","applied":"unknown","reason":"Two public C044 sheets print different stall and rated torque.","readings":[{"source_id":"c044-akizuki","stall_kg_cm":{"6V":12.5,"7.4V":16.0},"rated_kg_cm":{"6V":4.1,"7.4V":5.2}},{"source_id":"c044-seeed","stall_kg_cm":{"6V":24.3,"7.4V":27.4},"rated_kg_cm":{"6V":8.0,"7.4V":9.0}}]},"cable_cm":{"status":"disagree","readings":[{"source_id":"c044-seeed","cable_cm":15},{"source_id":"c044-akizuki","cable_cm":20}]},"supported":["Project list calls for quantity 2 at 7.4 V and 1/191 gear.","Both public C044 sheets agree on ratio 1/191.","The two public C044 sheets disagree on stall and rated torque."],"decision":"ask_supplier","question":{"en":"The SO101 leader list asks for two ST-3215-C044 at 7.4 V with 1/191 gear and three ST-3215-C046 at 7.4 V with 1/147 gear. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque. Which ratio and stall-torque row are printed on the units you would ship?","zh":"SO101 主动臂清单需要两只 ST-3215-C044（7.4 V，减速比 1/191）和三只 ST-3215-C046（7.4 V，减速比 1/147）。一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。两份公开的 C044 规格书堵转扭矩不一致。请确认拟发货实物上的减速比，以及所依据规格书中的堵转扭矩。"},"sources":[{"id":"so101-readme","issuer":"TheRobotStudio/SO-ARM100","kind":"project-parts-list","url":"https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83","sha256":"ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef","quoted":"STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3"},{"id":"so101-issue-161","issuer":"TheRobotStudio/SO-ARM100 issue 161","kind":"project-issue","url":"https://github.com/TheRobotStudio/SO-ARM100/issues/161","sha256":"4e71689935fc2785134cc1393120adb187237c279f01dfa8b99139ae7ae36d40","quoted":"two of the servo motors are unavailable on Alibaba (C044 and C046)"},{"id":"c044-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf","sha256":"10a23c3c12221d0cfd7d4d031cf93750d6ad86f129c91cb549bfbc89dd6464df","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"},{"id":"c044-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090141_Feetech_ST-3215-C044_Datasheet.pdf","sha256":"6e3a92b7dd77fe5fcd734c4db0f12d341130aa6f84c2eaad67833c18cafb4d4e","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},{"ok":true,"part_id":"ST-3215-C046","sku":"ST-3215-C046","catalog":"so101","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"SO101 leader arm","qty_on_project_list":3,"voltage_v":7.4,"revision":"unknown","ratio":{"status":"disagree","value":null,"project_claim":"1/147","reason":"C046 cover and gear-ratio row disagree on one public sheet. Ask the supplier which ratio is printed on the units to ship.","readings":[{"source_id":"c046-akizuki","cover":"1/191","table":"1/147"},{"source_id":"c046-seeed","cover":"1/147","table":"1/147"}]},"mass_g":55,"mass_note":"Public sheets print 55+/-1 g.","torque":{"status":"agree","unit_original":"kg.cm","readings":[{"source_id":"c046-seeed","stall_kg_cm":{"6V":9.2,"7.4V":14.4},"rated_kg_cm":{"6V":3.1,"7.4V":4.8}},{"source_id":"c046-akizuki","stall_kg_cm":{"6V":9.2,"7.4V":14.4},"rated_kg_cm":{"6V":3.1,"7.4V":4.8}}]},"cable_cm":null,"supported":["Project list calls for quantity 3 at 7.4 V and 1/147 gear.","Akizuki C046 cover prints 1:191 while the table and Seeed sheet print 1/147.","The two public C046 sheets agree on the printed stall and rated torque rows."],"decision":"ask_supplier","question":{"en":"The SO101 leader list asks for two ST-3215-C044 at 7.4 V with 1/191 gear and three ST-3215-C046 at 7.4 V with 1/147 gear. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque. Which ratio and stall-torque row are printed on the units you would ship?","zh":"SO101 主动臂清单需要两只 ST-3215-C044（7.4 V，减速比 1/191）和三只 ST-3215-C046（7.4 V，减速比 1/147）。一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。两份公开的 C044 规格书堵转扭矩不一致。请确认拟发货实物上的减速比，以及所依据规格书中的堵转扭矩。"},"sources":[{"id":"so101-readme","issuer":"TheRobotStudio/SO-ARM100","kind":"project-parts-list","url":"https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83","sha256":"ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef","quoted":"STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3"},{"id":"so101-issue-161","issuer":"TheRobotStudio/SO-ARM100 issue 161","kind":"project-issue","url":"https://github.com/TheRobotStudio/SO-ARM100/issues/161","sha256":"4e71689935fc2785134cc1393120adb187237c279f01dfa8b99139ae7ae36d40","quoted":"two of the servo motors are unavailable on Alibaba (C044 and C046)"},{"id":"c046-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf","sha256":"0ae6bb53f7f361aaf363145daacc5b44536a31137c2d5aede3dc45f62aa99c2c","quoted":"MODEL ST-3215-C046, cover 1:191, table 1/147"},{"id":"c046-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090142_Feetech_ST-3215-C046_Datasheet.pdf","sha256":"f6a82984f80d8017b9500c6e5827ba7d18682492211260b9da048d7a37e8769c","quoted":"MODEL ST-3215-C046, cover 1:147, table 1/147"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."}],"sources":[{"id":"so101-readme","issuer":"TheRobotStudio/SO-ARM100","kind":"project-parts-list","url":"https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83","sha256":"ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef","quoted":"STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3"},{"id":"so101-issue-161","issuer":"TheRobotStudio/SO-ARM100 issue 161","kind":"project-issue","url":"https://github.com/TheRobotStudio/SO-ARM100/issues/161","sha256":"4e71689935fc2785134cc1393120adb187237c279f01dfa8b99139ae7ae36d40","quoted":"two of the servo motors are unavailable on Alibaba (C044 and C046)"},{"id":"c044-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf","sha256":"10a23c3c12221d0cfd7d4d031cf93750d6ad86f129c91cb549bfbc89dd6464df","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"},{"id":"c044-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090141_Feetech_ST-3215-C044_Datasheet.pdf","sha256":"6e3a92b7dd77fe5fcd734c4db0f12d341130aa6f84c2eaad67833c18cafb4d4e","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"},{"id":"c046-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf","sha256":"0ae6bb53f7f361aaf363145daacc5b44536a31137c2d5aede3dc45f62aa99c2c","quoted":"MODEL ST-3215-C046, cover 1:191, table 1/147"},{"id":"c046-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090142_Feetech_ST-3215-C046_Datasheet.pdf","sha256":"f6a82984f80d8017b9500c6e5827ba7d18682492211260b9da048d7a37e8769c","quoted":"MODEL ST-3215-C046, cover 1:147, table 1/147"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},"openarm":{"ok":true,"catalog":"openarm","title":"OpenArm 2.0 J3 and J4 actuators","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","decision":"ask_supplier_revision","question":{"en":"The OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2 and J4 as DM-J4340-2EC quantity 2, with no hardware revision. Base and V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak. Which revision is printed on each motor, and can you keep the P and non-P suffixes on separate lines?","zh":"OpenArm 2.0 物料清单写明 J3 为 DM-J4340P-2EC，数量 2；J4 为 DM-J4340-2EC，数量 2，未写硬件版本。未标版本或标为 V1.0 的页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本，并把带 P 与不带 P 的型号分成两行。"},"distinctions":[{"field":"sku_suffix","status":"distinct","detail":"J3 is DM-J4340P-2EC. J4 is DM-J4340-2EC. Keep those suffixes on separate lines."},{"field":"mass","status":"distinct","detail":"J4340P manuals list about 375 g. J4340 manuals list about 362 g."},{"field":"torque_by_revision","status":"revision_unknown","detail":"Each SKU has two catalogue torque pairs. Unlabeled or V1.0 pages write 9 N.m rated and 27 N.m peak. V1.1 pages write 12 N.m rated and 40 N.m peak. The BOM line does not name a revision, so ask the supplier which revision is printed on each motor."},{"field":"openarm_series_table","status":"suffix_note","detail":"The OpenArm motor page groups the DM4340 series at 9 N.m rated, 27 N.m peak, 40:1 and 362 g, matching the J4340 figures rather than the J4340P mass."}],"parts":[{"ok":true,"part_id":"DM-J4340P-2EC","sku":"DM-J4340P-2EC","catalog":"openarm","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"OpenArm 2.0 J3","qty_on_project_list":2,"voltage_v":24.0,"revision":"unknown","ratio":"40:1","mass_g":375,"mass_note":"Approx","torque":{"status":"revision_unknown","applied":"unknown","reason":"BOM line has no revision. Unlabeled or V1.0 pages write 9/27 N.m. V1.1 pages write 12/40 N.m. Ask the supplier which revision is printed.","ratings":[{"revision_label":"unlabeled-or-V1.0","rated_n_m":9.0,"peak_n_m":27.0,"source_ids":["j4340p-en-specimen","j4340p-ja-specimen","j4340p-zh-base","openarm-motor-en"]},{"revision_label":"V1.1","rated_n_m":12.0,"peak_n_m":40.0,"source_ids":["j4340p-zh-v11"]}]},"cable_cm":null,"supported":["OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2.","The BOM line does not name a hardware revision.","Base or V1.0 labels quote 9 N.m rated and 27 N.m peak.","The V1.1 manufacturer page quotes 12 N.m rated and 40 N.m peak."],"decision":"ask_supplier_revision","question":{"en":"The OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2 and J4 as DM-J4340-2EC quantity 2, with no hardware revision. Base and V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak. Which revision is printed on each motor, and can you keep the P and non-P suffixes on separate lines?","zh":"OpenArm 2.0 物料清单写明 J3 为 DM-J4340P-2EC，数量 2；J4 为 DM-J4340-2EC，数量 2，未写硬件版本。未标版本或标为 V1.0 的页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本，并把带 P 与不带 P 的型号分成两行。"},"sources":[{"id":"openarm-bom-csv","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv","sha256":"c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07","quoted":"2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO"},{"id":"openarm-bom-xlsx","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx","sha256":"659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726","quoted":"J3 DM-J4340P-2EC quantity 2; J4 DM-J4340-2EC quantity 2"},{"id":"openarm-motor-en","issuer":"OpenArm docs","kind":"project-motor-page","url":"https://docs.openarm.dev/hardware/openarm-2.0/motor/","sha256":"574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC"},{"id":"j4340p-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 375 g"},{"id":"j4340p-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"DM-J4340P-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340p-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=101","sha256":"0579df038ebbdaab99fb7d957f9c8270797ff9b897b55cc9d9d4cce7115eef22","quoted":"DM-J4340P-2EC rated 9Nm peak 27Nm"},{"id":"j4340p-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=134","sha256":"2e64aeed7d0f15f043ce8481e43a958212913deae549a8191ccb06925b6f40d4","quoted":"DM-J4340P-2EC V1.1 rated 12Nm peak 40Nm"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},{"ok":true,"part_id":"DM-J4340-2EC","sku":"DM-J4340-2EC","catalog":"openarm","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"OpenArm 2.0 J4","qty_on_project_list":2,"voltage_v":24.0,"revision":"unknown","ratio":"40:1","mass_g":362,"mass_note":"approx","torque":{"status":"revision_unknown","applied":"unknown","reason":"BOM line has no revision. Unlabeled or V1.0 pages write 9/27 N.m. V1.1 pages write 12/40 N.m. Ask the supplier which revision is printed.","ratings":[{"revision_label":"unlabeled-or-V1.0","rated_n_m":9.0,"peak_n_m":27.0,"source_ids":["j4340-en-specimen","j4340-ja-specimen","j4340-zh-base","openarm-motor-en"]},{"revision_label":"V1.1","rated_n_m":12.0,"peak_n_m":40.0,"source_ids":["j4340-zh-v11"]}]},"cable_cm":null,"supported":["OpenArm 2.0 BOM lists J4 as DM-J4340-2EC quantity 2.","The BOM line does not name a hardware revision.","Base or V1.0 labels quote 9 N.m rated and 27 N.m peak.","The V1.1 manufacturer page quotes 12 N.m rated and 40 N.m peak."],"decision":"ask_supplier_revision","question":{"en":"The OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2 and J4 as DM-J4340-2EC quantity 2, with no hardware revision. Base and V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak. Which revision is printed on each motor, and can you keep the P and non-P suffixes on separate lines?","zh":"OpenArm 2.0 物料清单写明 J3 为 DM-J4340P-2EC，数量 2；J4 为 DM-J4340-2EC，数量 2，未写硬件版本。未标版本或标为 V1.0 的页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本，并把带 P 与不带 P 的型号分成两行。"},"sources":[{"id":"openarm-bom-csv","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv","sha256":"c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07","quoted":"2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO"},{"id":"openarm-bom-xlsx","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx","sha256":"659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726","quoted":"J3 DM-J4340P-2EC quantity 2; J4 DM-J4340-2EC quantity 2"},{"id":"openarm-motor-en","issuer":"OpenArm docs","kind":"project-motor-page","url":"https://docs.openarm.dev/hardware/openarm-2.0/motor/","sha256":"574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC"},{"id":"openarm-motor-ja","issuer":"OpenArm docs JA","kind":"project-motor-page","url":"https://docs.openarm.dev/ja/hardware/openarm-2.0/motor/","sha256":"b55ad91ab9355a236c8a64cdf3b8746c228d7c8afcf44f99eb1916c3f112d4a6","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m"},{"id":"j4340-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 362 g"},{"id":"j4340-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0/","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"DM-J4340-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0/","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=100","sha256":"28d279438b7eba1a9866d647b34222afe6fac28e7f63f62a3b0a337e28d12a56","quoted":"DM-J4340-2EC rated 9Nm peak 27Nm"},{"id":"j4340-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=135","sha256":"14cb369b8869e442f450c4453ace37e819b3a0f5557bf937b5756662db8258d5","quoted":"DM-J4340-2EC V1.1 rated 12Nm peak 40Nm"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."}],"sources":[{"id":"openarm-bom-csv","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv","sha256":"c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07","quoted":"2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO"},{"id":"openarm-bom-xlsx","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx","sha256":"659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726","quoted":"J3 DM-J4340P-2EC quantity 2; J4 DM-J4340-2EC quantity 2"},{"id":"openarm-motor-en","issuer":"OpenArm docs","kind":"project-motor-page","url":"https://docs.openarm.dev/hardware/openarm-2.0/motor/","sha256":"574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC"},{"id":"j4340p-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 375 g"},{"id":"j4340p-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"DM-J4340P-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340p-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=101","sha256":"0579df038ebbdaab99fb7d957f9c8270797ff9b897b55cc9d9d4cce7115eef22","quoted":"DM-J4340P-2EC rated 9Nm peak 27Nm"},{"id":"j4340p-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=134","sha256":"2e64aeed7d0f15f043ce8481e43a958212913deae549a8191ccb06925b6f40d4","quoted":"DM-J4340P-2EC V1.1 rated 12Nm peak 40Nm"},{"id":"openarm-motor-ja","issuer":"OpenArm docs JA","kind":"project-motor-page","url":"https://docs.openarm.dev/ja/hardware/openarm-2.0/motor/","sha256":"b55ad91ab9355a236c8a64cdf3b8746c228d7c8afcf44f99eb1916c3f112d4a6","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m"},{"id":"j4340-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 362 g"},{"id":"j4340-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0/","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"DM-J4340-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0/","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=100","sha256":"28d279438b7eba1a9866d647b34222afe6fac28e7f63f62a3b0a337e28d12a56","quoted":"DM-J4340-2EC rated 9Nm peak 27Nm"},{"id":"j4340-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=135","sha256":"14cb369b8869e442f450c4453ace37e819b3a0f5557bf937b5756662db8258d5","quoted":"DM-J4340-2EC V1.1 rated 12Nm peak 40Nm"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."}},"parts":{"ST-3215-C044":{"ok":true,"part_id":"ST-3215-C044","sku":"ST-3215-C044","catalog":"so101","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"SO101 leader arm","qty_on_project_list":2,"voltage_v":7.4,"revision":"unknown","ratio":{"status":"agree","value":"1/191","project_claim":"1/191","readings":[{"source_id":"c044-akizuki","cover":"1/191","table":"1/191"},{"source_id":"c044-seeed","cover":"1/191","table":"1/191"}]},"mass_g":55,"mass_note":"Public sheets print 55+/-1 g.","torque":{"status":"disagree","unit_original":"kg.cm","applied":"unknown","reason":"Two public C044 sheets print different stall and rated torque.","readings":[{"source_id":"c044-akizuki","stall_kg_cm":{"6V":12.5,"7.4V":16.0},"rated_kg_cm":{"6V":4.1,"7.4V":5.2}},{"source_id":"c044-seeed","stall_kg_cm":{"6V":24.3,"7.4V":27.4},"rated_kg_cm":{"6V":8.0,"7.4V":9.0}}]},"cable_cm":{"status":"disagree","readings":[{"source_id":"c044-seeed","cable_cm":15},{"source_id":"c044-akizuki","cable_cm":20}]},"supported":["Project list calls for quantity 2 at 7.4 V and 1/191 gear.","Both public C044 sheets agree on ratio 1/191.","The two public C044 sheets disagree on stall and rated torque."],"decision":"ask_supplier","question":{"en":"The SO101 leader list asks for two ST-3215-C044 at 7.4 V with 1/191 gear and three ST-3215-C046 at 7.4 V with 1/147 gear. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque. Which ratio and stall-torque row are printed on the units you would ship?","zh":"SO101 主动臂清单需要两只 ST-3215-C044（7.4 V，减速比 1/191）和三只 ST-3215-C046（7.4 V，减速比 1/147）。一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。两份公开的 C044 规格书堵转扭矩不一致。请确认拟发货实物上的减速比，以及所依据规格书中的堵转扭矩。"},"sources":[{"id":"so101-readme","issuer":"TheRobotStudio/SO-ARM100","kind":"project-parts-list","url":"https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83","sha256":"ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef","quoted":"STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3"},{"id":"so101-issue-161","issuer":"TheRobotStudio/SO-ARM100 issue 161","kind":"project-issue","url":"https://github.com/TheRobotStudio/SO-ARM100/issues/161","sha256":"4e71689935fc2785134cc1393120adb187237c279f01dfa8b99139ae7ae36d40","quoted":"two of the servo motors are unavailable on Alibaba (C044 and C046)"},{"id":"c044-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf","sha256":"10a23c3c12221d0cfd7d4d031cf93750d6ad86f129c91cb549bfbc89dd6464df","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"},{"id":"c044-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090141_Feetech_ST-3215-C044_Datasheet.pdf","sha256":"6e3a92b7dd77fe5fcd734c4db0f12d341130aa6f84c2eaad67833c18cafb4d4e","quoted":"MODEL ST-3215-C044, cover 1:191, table 1/191"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},"ST-3215-C046":{"ok":true,"part_id":"ST-3215-C046","sku":"ST-3215-C046","catalog":"so101","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"SO101 leader arm","qty_on_project_list":3,"voltage_v":7.4,"revision":"unknown","ratio":{"status":"disagree","value":null,"project_claim":"1/147","reason":"C046 cover and gear-ratio row disagree on one public sheet. Ask the supplier which ratio is printed on the units to ship.","readings":[{"source_id":"c046-akizuki","cover":"1/191","table":"1/147"},{"source_id":"c046-seeed","cover":"1/147","table":"1/147"}]},"mass_g":55,"mass_note":"Public sheets print 55+/-1 g.","torque":{"status":"agree","unit_original":"kg.cm","readings":[{"source_id":"c046-seeed","stall_kg_cm":{"6V":9.2,"7.4V":14.4},"rated_kg_cm":{"6V":3.1,"7.4V":4.8}},{"source_id":"c046-akizuki","stall_kg_cm":{"6V":9.2,"7.4V":14.4},"rated_kg_cm":{"6V":3.1,"7.4V":4.8}}]},"cable_cm":null,"supported":["Project list calls for quantity 3 at 7.4 V and 1/147 gear.","Akizuki C046 cover prints 1:191 while the table and Seeed sheet print 1/147.","The two public C046 sheets agree on the printed stall and rated torque rows."],"decision":"ask_supplier","question":{"en":"The SO101 leader list asks for two ST-3215-C044 at 7.4 V with 1/191 gear and three ST-3215-C046 at 7.4 V with 1/147 gear. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque. Which ratio and stall-torque row are printed on the units you would ship?","zh":"SO101 主动臂清单需要两只 ST-3215-C044（7.4 V，减速比 1/191）和三只 ST-3215-C046（7.4 V，减速比 1/147）。一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。两份公开的 C044 规格书堵转扭矩不一致。请确认拟发货实物上的减速比，以及所依据规格书中的堵转扭矩。"},"sources":[{"id":"so101-readme","issuer":"TheRobotStudio/SO-ARM100","kind":"project-parts-list","url":"https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83","sha256":"ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef","quoted":"STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3"},{"id":"so101-issue-161","issuer":"TheRobotStudio/SO-ARM100 issue 161","kind":"project-issue","url":"https://github.com/TheRobotStudio/SO-ARM100/issues/161","sha256":"4e71689935fc2785134cc1393120adb187237c279f01dfa8b99139ae7ae36d40","quoted":"two of the servo motors are unavailable on Alibaba (C044 and C046)"},{"id":"c046-akizuki","issuer":"Akizuki Denshi hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf","sha256":"0ae6bb53f7f361aaf363145daacc5b44536a31137c2d5aede3dc45f62aa99c2c","quoted":"MODEL ST-3215-C046, cover 1:191, table 1/147"},{"id":"c046-seeed","issuer":"Seeed Studio hosted FEETECH sheet","kind":"distributor-datasheet","url":"https://files.seeedstudio.com/products/Feetech/101090142_Feetech_ST-3215-C046_Datasheet.pdf","sha256":"f6a82984f80d8017b9500c6e5827ba7d18682492211260b9da048d7a37e8769c","quoted":"MODEL ST-3215-C046, cover 1:147, table 1/147"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},"DM-J4340P-2EC":{"ok":true,"part_id":"DM-J4340P-2EC","sku":"DM-J4340P-2EC","catalog":"openarm","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"OpenArm 2.0 J3","qty_on_project_list":2,"voltage_v":24.0,"revision":"unknown","ratio":"40:1","mass_g":375,"mass_note":"Approx","torque":{"status":"revision_unknown","applied":"unknown","reason":"BOM line has no revision. Unlabeled or V1.0 pages write 9/27 N.m. V1.1 pages write 12/40 N.m. Ask the supplier which revision is printed.","ratings":[{"revision_label":"unlabeled-or-V1.0","rated_n_m":9.0,"peak_n_m":27.0,"source_ids":["j4340p-en-specimen","j4340p-ja-specimen","j4340p-zh-base","openarm-motor-en"]},{"revision_label":"V1.1","rated_n_m":12.0,"peak_n_m":40.0,"source_ids":["j4340p-zh-v11"]}]},"cable_cm":null,"supported":["OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2.","The BOM line does not name a hardware revision.","Base or V1.0 labels quote 9 N.m rated and 27 N.m peak.","The V1.1 manufacturer page quotes 12 N.m rated and 40 N.m peak."],"decision":"ask_supplier_revision","question":{"en":"The OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2 and J4 as DM-J4340-2EC quantity 2, with no hardware revision. Base and V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak. Which revision is printed on each motor, and can you keep the P and non-P suffixes on separate lines?","zh":"OpenArm 2.0 物料清单写明 J3 为 DM-J4340P-2EC，数量 2；J4 为 DM-J4340-2EC，数量 2，未写硬件版本。未标版本或标为 V1.0 的页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本，并把带 P 与不带 P 的型号分成两行。"},"sources":[{"id":"openarm-bom-csv","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv","sha256":"c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07","quoted":"2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO"},{"id":"openarm-bom-xlsx","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx","sha256":"659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726","quoted":"J3 DM-J4340P-2EC quantity 2; J4 DM-J4340-2EC quantity 2"},{"id":"openarm-motor-en","issuer":"OpenArm docs","kind":"project-motor-page","url":"https://docs.openarm.dev/hardware/openarm-2.0/motor/","sha256":"574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC"},{"id":"j4340p-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 375 g"},{"id":"j4340p-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3","quoted":"DM-J4340P-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340p-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0/","sha256":"1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca","quoted":"DM-J4340P-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340p-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=101","sha256":"0579df038ebbdaab99fb7d957f9c8270797ff9b897b55cc9d9d4cce7115eef22","quoted":"DM-J4340P-2EC rated 9Nm peak 27Nm"},{"id":"j4340p-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=134","sha256":"2e64aeed7d0f15f043ce8481e43a958212913deae549a8191ccb06925b6f40d4","quoted":"DM-J4340P-2EC V1.1 rated 12Nm peak 40Nm"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."},"DM-J4340-2EC":{"ok":true,"part_id":"DM-J4340-2EC","sku":"DM-J4340-2EC","catalog":"openarm","dated":"2026-12-26","dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","role":"OpenArm 2.0 J4","qty_on_project_list":2,"voltage_v":24.0,"revision":"unknown","ratio":"40:1","mass_g":362,"mass_note":"approx","torque":{"status":"revision_unknown","applied":"unknown","reason":"BOM line has no revision. Unlabeled or V1.0 pages write 9/27 N.m. V1.1 pages write 12/40 N.m. Ask the supplier which revision is printed.","ratings":[{"revision_label":"unlabeled-or-V1.0","rated_n_m":9.0,"peak_n_m":27.0,"source_ids":["j4340-en-specimen","j4340-ja-specimen","j4340-zh-base","openarm-motor-en"]},{"revision_label":"V1.1","rated_n_m":12.0,"peak_n_m":40.0,"source_ids":["j4340-zh-v11"]}]},"cable_cm":null,"supported":["OpenArm 2.0 BOM lists J4 as DM-J4340-2EC quantity 2.","The BOM line does not name a hardware revision.","Base or V1.0 labels quote 9 N.m rated and 27 N.m peak.","The V1.1 manufacturer page quotes 12 N.m rated and 40 N.m peak."],"decision":"ask_supplier_revision","question":{"en":"The OpenArm 2.0 BOM lists J3 as DM-J4340P-2EC quantity 2 and J4 as DM-J4340-2EC quantity 2, with no hardware revision. Base and V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak. Which revision is printed on each motor, and can you keep the P and non-P suffixes on separate lines?","zh":"OpenArm 2.0 物料清单写明 J3 为 DM-J4340P-2EC，数量 2；J4 为 DM-J4340-2EC，数量 2，未写硬件版本。未标版本或标为 V1.0 的页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本，并把带 P 与不带 P 的型号分成两行。"},"sources":[{"id":"openarm-bom-csv","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv","sha256":"c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07","quoted":"2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO"},{"id":"openarm-bom-xlsx","issuer":"OpenArm published BOM spreadsheet","kind":"project-bom","url":"https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx","sha256":"659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726","quoted":"J3 DM-J4340P-2EC quantity 2; J4 DM-J4340-2EC quantity 2"},{"id":"openarm-motor-en","issuer":"OpenArm docs","kind":"project-motor-page","url":"https://docs.openarm.dev/hardware/openarm-2.0/motor/","sha256":"574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC"},{"id":"openarm-motor-ja","issuer":"OpenArm docs JA","kind":"project-motor-page","url":"https://docs.openarm.dev/ja/hardware/openarm-2.0/motor/","sha256":"b55ad91ab9355a236c8a64cdf3b8746c228d7c8afcf44f99eb1916c3f112d4a6","quoted":"DM4340 series rated torque 9 N.m, peak torque 27 N.m"},{"id":"j4340-en-compile","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"V1.0 document. Voltage 24 V, ratio 40:1, mass about 362 g"},{"id":"j4340-en-specimen","issuer":"DAMIAO / Enactic English manual","kind":"manufacturer-manual-en","url":"https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0/","sha256":"326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b","quoted":"DM-J4340-2EC V1.0 Rated torque 9NM Peak torque 27NM"},{"id":"j4340-ja-compile","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-ja-specimen","issuer":"DAMIAO / Enactic Japanese manual","kind":"manufacturer-manual-ja","url":"https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0/","sha256":"2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1","quoted":"DM-J4340-2EC rated torque 9NM peak torque 27NM"},{"id":"j4340-zh-base","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=100","sha256":"28d279438b7eba1a9866d647b34222afe6fac28e7f63f62a3b0a337e28d12a56","quoted":"DM-J4340-2EC rated 9Nm peak 27Nm"},{"id":"j4340-zh-v11","issuer":"Shenzhen Damiao Technology Co., Ltd.","kind":"manufacturer-page","url":"https://www.damiaokeji.com/index.php?c=show&id=135","sha256":"14cb369b8869e442f450c4453ace37e819b3a0f5557bf937b5756662db8258d5","quoted":"DM-J4340-2EC V1.1 rated 12Nm peak 40Nm"}],"quote":{"offers":"/v1/offers","contact":"contact@neomorphic.io"},"notice":"Written specifications for SO101 and OpenArm 2.0. Ask the supplier to confirm the revision on the units it will ship."}},"unknown":{"ok":false,"error":"unknown_part","reason":"This identifier is not in the public SO101 or OpenArm records.","examples":["ST-3215-C044","ST-3215-C046","DM-J4340P-2EC","DM-J4340-2EC","so101","openarm"],"dataset_sha256":"fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6","dated":"2026-12-26"},"invalid":{"ok":false,"error":"invalid_input","reason":"Send a catalog name or a public part identifier.","examples":["ST-3215-C044","ST-3215-C046","DM-J4340P-2EC","DM-J4340-2EC","so101","openarm"]},"unsupported":{"ok":false,"error":"unsupported_input","reason":"This service accepts a catalog name or a public part identifier.","examples":["ST-3215-C044","ST-3215-C046","DM-J4340P-2EC","DM-J4340-2EC","so101","openarm"]},"offers":{"ok":true,"name":"Parts Desk by Neomorphic","quote_requests":"contact@neomorphic.io","offers":[{"id":"supplier-record-comparison","usd":"199","summary":"Factory and specification dossier with supplier records, cited data sheets, differences to confirm and a ready-to-send request for quotation."},{"id":"scoped-bom-rfq","usd":"750 to 1500","summary":"Bill of materials, English and Chinese quotation requests and URDF or MJCF simulator files from agreed geometry."},{"id":"supplier-export-kit","usd":"1500 to 2500","summary":"Factory export kit with English part records, MCP tools, an A2A card, llms.txt and simulator files from agreed geometry."}],"note":"Send the part code, intended use and desired output for a written quote. Public part checks are free."},"kit":{"ok":true,"skill":"Get the parts kit","invoke":"Get the parts kit","selector":{"operation":"kit"},"repo":"https://github.com/epistemedeus/parts-desk","release_file":"offline/release.json","release_sha256":"0f165efbb6fca889e42ced074d5c104bbd8201685e2cd9047821421ce598565e","download_url":"https://github.com/epistemedeus/parts-desk/releases/download/parts-kit-v1.0.0/parts-kit.zip","archive_bytes":286343,"archive_sha256":"5dbf409f09c3a398bcb4946c08c7929dce962d8d1fdd183c8c1af3719d57a961","setup":"In an empty directory with Python 3.12 and venv, run the first command in a POSIX shell for the sample. The remaining checks are optional.","python":"3.12","commands":["python3.12 -I -c 'import hashlib, io, os, urllib.request, zipfile\nif os.listdir():\n    raise SystemExit(\"Start in an empty directory\")\nwith urllib.request.urlopen(\"https://github.com/epistemedeus/parts-desk/releases/download/parts-kit-v1.0.0/parts-kit.zip\", timeout=60) as response:\n    data = response.read(286344)\nif len(data) != 286343 or hashlib.sha256(data).hexdigest() != \"5dbf409f09c3a398bcb4946c08c7929dce962d8d1fdd183c8c1af3719d57a961\":\n    raise SystemExit(\"Kit download failed verification\")\nwith zipfile.ZipFile(io.BytesIO(data)) as kit:\n    if hashlib.sha256(kit.read(\"offline/release.json\")).hexdigest() != \"0f165efbb6fca889e42ced074d5c104bbd8201685e2cd9047821421ce598565e\":\n        raise SystemExit(\"Kit manifest failed verification\")\n    os.mkdir(\"offline\")\n    kit.extractall()' &&\npython3.12 -I -m venv .venv &&\n.venv/bin/python3 -m pip install -r offline/requirements.txt &&\n.venv/bin/python3 offline/client.py sample",".venv/bin/python3 offline/client.py run --input offline/sample.json",".venv/bin/python3 offline/metrology_seal.py sample",".venv/bin/python3 offline/metrology_seal.py self-test"],"sample":{"ok":true,"feasible":true,"optimal":true,"status":"optimal","schema":"parts-offer-kit.v1","supplier_count":1,"line_count":2,"rejected_offer_count":6,"held_line_count":0,"within_budget":true,"question":"Review the local plan. No order is released until book-keeping and supplier consent.","note":"Fictional sample. Not a quote, stock record, or certificate."},"quote_requests":"contact@neomorphic.io","quote_usd":"199","local_only":true,"note":"Keep the parts list and offers on the machine that runs the kit. Share only a later mutual-consent result."},"image":"https://neomorphic.io/favicon.svg","nanda":"https://api.nandaindex.org/api/v1/resolve?locator=urn%3Aair%3Aneomorphic.io%3Aagent%3Aneomorphic","registration_type":"https://eips.ethereum.org/EIPS/eip-8004#registration-v1"};
const MAX_BODY = 16384;
const MAX_TEXT = 256;
const PART_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,62}$/;
const BLOCKED = new Set(["bom","raw_bom","contact","contacts","email","phone","address","wholesale","signature","signatures","private_key","password","secret","token","api_key","authorization"]);
const ALLOWED = new Set(["catalog","part_id","operation","text"]);
const PHRASES = {
  "show so101 leader parts": {catalog: "so101"},
  "show openarm 2.0 parts": {catalog: "openarm"},
  "show openarm parts": {catalog: "openarm"},
  "get the parts kit": {operation: "kit"}
};
const INTERNAL_UA = "Pilot-Internal-QA/1.0";
const COUNTS = {get: 0, a2a: 0, mcp: 0};
const SKILLS = [
  {id:"so101-parts",name:"SO101 leader parts",description:"Return the public SO101 C044 and C046 records, source links, and the buyer question.",tags:["so101","parts","evidence"],examples:["Show SO101 leader parts","{\"catalog\":\"so101\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"openarm-parts",name:"OpenArm 2.0 J3 and J4 parts",description:"Return the public OpenArm J3 and J4 records, revision torque pairs, source links, and the buyer question.",tags:["openarm","parts","evidence"],examples:["Show OpenArm 2.0 parts","{\"catalog\":\"openarm\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"part-lookup",name:"Public part lookup",description:"Return one public SO101 or OpenArm part record with source links and remaining uncertainty.",tags:["parts","lookup"],examples:["ST-3215-C046","{\"part_id\":\"DM-J4340P-2EC\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"parts-kit",name:"Get the parts kit",description:"Return a compact recipe for running the offline parts kit on your machine. Input files stay local.",tags:["kit","offline","recipe"],examples:["Get the parts kit","{\"operation\":\"kit\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]}
];
const KIT_OUTPUT = {type:"object",properties:{ok:{type:"boolean"},skill:{type:"string"},invoke:{type:"string"},selector:{type:"object",properties:{operation:{type:"string"}},required:["operation"]},repo:{type:"string"},release_file:{type:"string"},release_sha256:{type:"string"},download_url:{type:"string"},archive_bytes:{type:"integer"},archive_sha256:{type:"string"},setup:{type:"string"},python:{type:"string"},commands:{type:"array",items:{type:"string"}},sample:{type:"object",properties:{ok:{type:"boolean"},feasible:{type:"boolean"},optimal:{type:"boolean"},status:{type:"string"},schema:{type:"string"},supplier_count:{type:"integer"},line_count:{type:"integer"},rejected_offer_count:{type:"integer"},held_line_count:{type:"integer"},within_budget:{type:"boolean"},question:{type:"string"},note:{type:"string"}},required:["ok","feasible","status","question"]},quote:{type:"string"},quote_requests:{type:"string"},quote_usd:{type:"string"},local_only:{type:"boolean"},note:{type:"string"}},required:["ok","skill","invoke","selector","repo","release_file","release_sha256","download_url","archive_bytes","archive_sha256","setup","commands","sample","quote","quote_requests","local_only"]};
const TOOLS = [
  {name:"get_catalog",description:"Return the public SO101 or OpenArm catalog with source links.",inputSchema:{type:"object",properties:{catalog:{type:"string"}},required:["catalog"]},outputSchema:{type:"object",additionalProperties:true},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}},
  {name:"get_part",description:"Return one public SO101 or OpenArm part record.",inputSchema:{type:"object",properties:{part_id:{type:"string"}},required:["part_id"]},outputSchema:{type:"object",additionalProperties:true},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}},
  {name:"get_parts_kit",title:"Get the parts kit",description:"Return the offline parts kit recipe, release hash, sample outcome and quote route. Read only.",inputSchema:{type:"object",properties:{},additionalProperties:false},outputSchema:KIT_OUTPUT,annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}}
];

function jsonResponse(data, status, extra) {
  const headers = Object.assign({
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": "*",
    "access-control-allow-headers": "content-type, accept, a2a-version, mcp-protocol-version, mcp-method, mcp-name, x-pilot-traffic",
    "access-control-allow-methods": "GET, HEAD, POST, OPTIONS"
  }, extra || {});
  return new Response(JSON.stringify(data), {status: status || 200, headers});
}

function textResponse(body, status, type) {
  return new Response(body, {status: status || 200, headers: {
    "content-type": type || "text/plain; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": "*"
  }});
}

function empty(status, headers) {
  return new Response(null, {status: status || 200, headers: headers || {}});
}

function canonicalOrigin(request) {
  const url = new URL(request.url);
  const host = url.hostname.toLowerCase();
  if (url.protocol === "https:" && host.endsWith(".workers.dev") && host !== "workers.dev") {
    return "https://" + url.host;
  }
  if (host === "127.0.0.1" || host === "localhost" || host === "[::1]") {
    return url.origin;
  }
  return "";
}

function abs(origin, path) {
  return origin ? origin + path : path;
}

function isInternal(request) {
  const ua = request.headers.get("user-agent") || "";
  const traffic = (request.headers.get("x-pilot-traffic") || "").toLowerCase();
  return ua === INTERNAL_UA || traffic === "internal-qa";
}

function count(mode, result, request) {
  if (isInternal(request) || !result || !result.ok) return;
  if (!(result.catalog || result.part_id)) return;
  COUNTS[mode] = (COUNTS[mode] || 0) + 1;
}

function classifySuccess(result) {
  if (!result || result.ok !== true) return null;
  if (Array.isArray(result.offers) && result.quote_requests) return {outcome: "offers", group: "none"};
  if (result.skill === "Get the parts kit" && result.selector && result.selector.operation === "kit") {
    return {outcome: "kit", group: "none"};
  }
  const group = result.catalog;
  if (group !== "so101" && group !== "openarm") return null;
  if (typeof result.part_id === "string" || typeof result.sku === "string") return {outcome: "part", group};
  if (Array.isArray(result.parts)) return {outcome: "catalog", group};
  return null;
}

function recordSuccess(env, request, transport, result, gate) {
  if (!gate || gate.wrote) return;
  if (transport !== "get" && transport !== "a2a" && transport !== "mcp") return;
  const classified = classifySuccess(result);
  if (!classified) return;
  const traffic = isInternal(request) ? "qa" : "unattributed";
  if (classified.outcome !== "catalog" && classified.outcome !== "part" && classified.outcome !== "kit" && classified.outcome !== "offers") return;
  if (classified.group !== "so101" && classified.group !== "openarm" && classified.group !== "none") return;
  try {
    const binding = env && env.PARTS_EVENTS;
    if (!binding || typeof binding.writeDataPoint !== "function") return;
    gate.wrote = true;
    binding.writeDataPoint({
      indexes: ["parts-desk"],
      blobs: [transport, classified.outcome, classified.group, traffic],
      doubles: [1]
    });
  } catch (err) {
    gate.wrote = true;
  }
}

function resolveId(value) {
  if (typeof value !== "string") return null;
  const raw = value.trim();
  if (!raw || raw.length > MAX_TEXT) return null;
  const compact = raw.replace(/ /g, "");
  if (!PART_ID_RE.test(compact)) return null;
  return CACHE.aliases[compact.toUpperCase()] || CACHE.aliases[raw.toUpperCase()] || null;
}

function lookup(id) {
  const resolved = resolveId(id) || (typeof id === "string" ? id : "");
  if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
  if (CACHE.parts[resolved]) return CACHE.parts[resolved];
  return CACHE.unknown;
}

function parseText(text) {
  const raw = (text || "").trim();
  if (!raw) return {};
  if (raw.length > MAX_TEXT) return {_parse_error: "too_long"};
  if (raw.startsWith("{")) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
      return {_parse_error: "JSON request must be an object"};
    } catch (err) {
      return {_parse_error: "JSON request must be an object"};
    }
  }
  const phrase = PHRASES[raw.toLowerCase()];
  if (phrase) return Object.assign({}, phrase);
  const resolved = resolveId(raw);
  if (resolved) {
    if (resolved === "so101" || resolved === "openarm") return {catalog: resolved};
    return {part_id: resolved};
  }
  return {_parse_error: "Send a catalog name or a public part identifier."};
}

function blocked(payload) {
  return Object.keys(payload).some((key) => BLOCKED.has(String(key).trim().toLowerCase()));
}

function kitRecord(origin) {
  const kit = CACHE.kit || {};
  return {
    ok: true,
    skill: kit.skill,
    invoke: kit.invoke,
    selector: kit.selector,
    repo: kit.repo,
    release_file: kit.release_file,
    release_sha256: kit.release_sha256,
    download_url: kit.download_url,
    archive_bytes: kit.archive_bytes,
    archive_sha256: kit.archive_sha256,
    setup: kit.setup,
    python: kit.python,
    commands: kit.commands,
    sample: kit.sample,
    quote: abs(origin, "/v1/offers"),
    quote_requests: kit.quote_requests,
    quote_usd: kit.quote_usd,
    local_only: true,
    note: kit.note
  };
}

function handlePayload(payload, origin) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) return CACHE.invalid;
  if (payload._parse_error) return CACHE.invalid;
  if (blocked(payload)) return CACHE.unsupported;
  const extra = Object.keys(payload).filter((key) => !ALLOWED.has(key) && !String(key).startsWith("_"));
  if (extra.length) return CACHE.unsupported;
  if (payload.catalog) {
    if (typeof payload.catalog !== "string" || payload.catalog.length > MAX_TEXT) return CACHE.invalid;
    const resolved = resolveId(payload.catalog);
    if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
    return CACHE.unknown;
  }
  if (payload.part_id !== undefined && payload.part_id !== null) {
    if (typeof payload.part_id !== "string" || payload.part_id.length > MAX_TEXT) return CACHE.invalid;
    const resolved = resolveId(payload.part_id);
    if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
    if (resolved) return CACHE.parts[resolved];
    return CACHE.unknown;
  }
  if (payload.text) {
    if (typeof payload.text !== "string") return CACHE.invalid;
    return handlePayload(parseText(payload.text), origin);
  }
  if (payload.operation) {
    const operation = String(payload.operation).trim().toLowerCase();
    if (operation === "kit") return kitRecord(origin);
    if (operation === "so101" || operation === "openarm") return CACHE.catalogs[operation];
    return CACHE.invalid;
  }
  return CACHE.invalid;
}

function sortedStringify(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(sortedStringify).join(",") + "]";
  const keys = Object.keys(value).sort();
  return "{" + keys.map((key) => JSON.stringify(key) + ":" + sortedStringify(value[key])).join(",") + "}";
}

function indexRecord(origin) {
  return {
    name: "Parts Desk by Neomorphic",
    dated: CACHE.dated,
    dataset_sha256: CACHE.dataset_sha256,
    calls: [
      {method: "GET", url: abs(origin, "/v1/parts/so101")},
      {method: "GET", url: abs(origin, "/v1/parts/openarm")}
    ],
    next: "Send the buyer question from either catalog to a supplier, or request a quote.",
    quote_requests: "contact@neomorphic.io",
    prices: CACHE.offers.offers.map((row) => ({id: row.id, usd: row.usd, summary: row.summary})),
    a2a_card: abs(origin, "/.well-known/agent-card.json"),
    a2a: abs(origin, "/a2a"),
    mcp: abs(origin, "/mcp"),
    offers: abs(origin, "/v1/offers"),
    quote: abs(origin, "/v1/offers"),
    llms: abs(origin, "/llms.txt"),
    kit: abs(origin, "/v1/kit"),
    registration: abs(origin, "/.well-known/agent-registration.json")
  };
}

function cardRecord(origin) {
  return {
    name: "Parts Desk by Neomorphic",
    description: "Public SO101 and OpenArm 2.0 part records with source links, preserved specification differences, and a buyer question in English and Chinese. Ask for the parts kit to run the offline comparison on your machine.",
    version: "1.0.0",
    supportedInterfaces: [{url: abs(origin, "/a2a"), protocolBinding: "JSONRPC", protocolVersion: "1.0"}],
    capabilities: {streaming: false, pushNotifications: false},
    defaultInputModes: ["text/plain", "application/json"],
    defaultOutputModes: ["application/json", "text/plain"],
    documentationUrl: abs(origin, "/llms.txt"),
    skills: SKILLS
  };
}

function registrationRecord(origin) {
  return {
    type: CACHE.registration_type,
    name: "Parts Desk by Neomorphic",
    description: "Public SO101 and OpenArm 2.0 part records, plus a recipe for the offline parts kit.",
    image: CACHE.image,
    services: [
      {name: "web", endpoint: abs(origin, "/llms.txt")},
      {name: "A2A", endpoint: abs(origin, "/.well-known/agent-card.json"), version: "1.0"},
      {name: "MCP", endpoint: abs(origin, "/mcp"), version: "2026-07-28"},
      {name: "NANDA", endpoint: CACHE.nanda}
    ],
    x402Support: false,
    active: true,
    registrations: []
  };
}

function usageRecord() {
  return {
    ok: true,
    dated: CACHE.dated,
    completed_catalogue_lookups: {get: COUNTS.get, a2a: COUNTS.a2a, mcp: COUNTS.mcp},
    storage: "in-memory",
    note: "In-memory counts for this isolate since it started. These are not durable metrics, independent users, or revenue."
  };
}

function llmsText(origin) {
  const lines = [
    "# Parts Desk by Neomorphic",
    "",
    "Check a robot part before you order. Public SO101 and OpenArm 2.0 records include the part code, conflicting specification rows, source links, and a buyer question in English and Chinese.",
    "",
    "## Catalogs",
    "- " + abs(origin, "/v1/parts/so101"),
    "- " + abs(origin, "/v1/parts/openarm"),
    "",
    "## Quote",
    "Public part checks are free. Written quotes go to contact@neomorphic.io.",
    "- USD 199: Factory and specification dossier with supplier records, cited data sheets, differences to confirm and a ready-to-send request for quotation.",
    "- USD 750 to 1500: Bill of materials, English and Chinese quotation requests and URDF or MJCF simulator files from agreed geometry.",
    "- USD 1500 to 2500: Factory export kit with English part records, MCP tools, an A2A card, llms.txt and simulator files from agreed geometry.",
    "- Prices and deliverables: " + abs(origin, "/v1/offers"),
    "",
    "## Agent interfaces",
    "- A2A card: " + abs(origin, "/.well-known/agent-card.json"),
    "- A2A JSON-RPC: " + abs(origin, "/a2a"),
    "- MCP: " + abs(origin, "/mcp"),
    "- Registration: " + abs(origin, "/.well-known/agent-registration.json"),
    "",
    "## Parts kit",
    "Run the offline kit on your machine. Input files stay there.",
    "- Recipe: " + abs(origin, "/v1/kit"),
    "- A2A: Get the parts kit",
    "- JSON: {\"operation\":\"kit\"}",
    "- MCP tool: get_parts_kit",
    "- Repo: " + ((CACHE.kit && CACHE.kit.repo) || ""),
    "- offline/release.json SHA-256: " + ((CACHE.kit && CACHE.kit.release_sha256) || ""),
    "- Sample: python3 offline/client.py sample",
    "",
    "Send a catalog name or a public part identifier. Unknown identifiers return the known examples."
  ];
  return lines.join("\n") + "\n";
}

function rpcError(id, code, message, data) {
  const error = {code, message};
  if (data) error.data = data;
  return {jsonrpc: "2.0", id: id === undefined ? null : id, error};
}

function a2aVersion(request, url) {
  return request.headers.get("a2a-version") || url.searchParams.get("A2A-Version") || url.searchParams.get("a2a-version") || "0.3";
}

function payloadFromMessage(message) {
  const parts = (message && message.parts) || [];
  for (const part of parts) {
    if (part && part.data && typeof part.data === "object" && !Array.isArray(part.data)) return part.data;
  }
  const texts = [];
  for (const part of parts) {
    if (part && typeof part.text === "string") texts.push(part.text);
  }
  return parseText(texts.join("\n"));
}

function a2aMessage(result) {
  return {
    messageId: crypto.randomUUID(),
    role: "ROLE_AGENT",
    parts: [
      {text: sortedStringify(result), mediaType: "application/json"},
      {data: result, mediaType: "application/json"}
    ]
  };
}

async function readBody(request) {
  const declared = request.headers.get("content-length");
  if (declared !== null && declared !== "") {
    const n = Number(declared);
    if (!Number.isFinite(n) || n < 0) return {error: jsonResponse(CACHE.invalid, 400)};
    if (n > MAX_BODY) return {error: jsonResponse({ok:false, error:"request_too_large", reason:"Request body exceeds the public size bound."}, 413)};
  }
  const buf = await request.arrayBuffer();
  if (buf.byteLength > MAX_BODY) return {error: jsonResponse({ok:false, error:"request_too_large", reason:"Request body exceeds the public size bound."}, 413)};
  return {text: new TextDecoder().decode(buf)};
}

async function handleA2A(request, url, origin, env, gate) {
  if (request.method !== "POST") return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST a JSON-RPC body to /a2a."}, 405);
  const version = a2aVersion(request, url);
  const body = await readBody(request);
  if (body.error) return body.error;
  let rpc;
  try { rpc = JSON.parse(body.text); } catch (err) {
    return jsonResponse(rpcError(null, -32700, "Invalid JSON payload"), 200);
  }
  const id = rpc && Object.prototype.hasOwnProperty.call(rpc, "id") ? rpc.id : null;
  if (version !== "1.0") {
    return jsonResponse(rpcError(id, -32009, "A2A version '" + version + "' is not supported by this handler. Expected version '1.0'.", [{
      "@type": "type.googleapis.com/google.rpc.ErrorInfo",
      reason: "VERSION_NOT_SUPPORTED",
      domain: "a2a-protocol.org",
      metadata: {}
    }]), 200);
  }
  if (!rpc || rpc.jsonrpc !== "2.0" || typeof rpc.method !== "string") {
    return jsonResponse(rpcError(id, -32600, "Request payload validation error"), 200);
  }
  const unsupported = {
    GetTask: "Task retrieval is not supported.",
    ListTasks: "Task listing is not supported.",
    CancelTask: "Cancel is not supported.",
    SubscribeToTask: "Task subscription is not supported.",
    CreateTaskPushNotificationConfig: "Push notifications are not supported.",
    GetTaskPushNotificationConfig: "Push notifications are not supported.",
    ListTaskPushNotificationConfigs: "Push notifications are not supported.",
    DeleteTaskPushNotificationConfig: "Push notifications are not supported.",
    SendStreamingMessage: "Streaming is not supported."
  };
  if (unsupported[rpc.method]) {
    return jsonResponse(rpcError(id, -32004, unsupported[rpc.method]), 200);
  }
  if (rpc.method !== "SendMessage") {
    return jsonResponse(rpcError(id, -32601, "Method not found"), 200);
  }
  const message = rpc.params && rpc.params.message;
  if (!message || !message.messageId || message.role !== "ROLE_USER" || !Array.isArray(message.parts) || !message.parts.length) {
    return jsonResponse(rpcError(id, -32602, "message needs a messageId, role ROLE_USER and at least one part"), 200);
  }
  const result = handlePayload(payloadFromMessage(message), origin);
  count("a2a", result, request);
  recordSuccess(env, request, "a2a", result, gate);
  return jsonResponse({jsonrpc: "2.0", id, result: {message: a2aMessage(result)}}, 200);
}

function mcpToolsResult(modern) {
  const result = {tools: TOOLS};
  if (modern) {
    result.resultType = "complete";
    result.cacheScope = "public";
    result.ttlMs = 0;
    result._meta = {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}};
  }
  return result;
}

function mcpCallResult(record, modern) {
  const result = {
    content: [{type: "text", text: JSON.stringify(record)}],
    structuredContent: record,
    isError: false
  };
  if (modern) {
    result.resultType = "complete";
    result._meta = {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}};
  }
  return result;
}

function isModernMcp(request, rpc) {
  const header = request.headers.get("mcp-protocol-version") || "";
  return header === "2026-07-28" || (rpc && rpc.method === "server/discover");
}

async function handleMcp(request, origin, env, gate) {
  if (request.method === "GET" || request.method === "HEAD") {
    return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST JSON-RPC to /mcp."}, 405);
  }
  if (request.method !== "POST") return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST JSON-RPC to /mcp."}, 405);
  const body = await readBody(request);
  if (body.error) return body.error;
  let rpc;
  try { rpc = JSON.parse(body.text); } catch (err) {
    return jsonResponse(rpcError(null, -32700, "Parse error"), 400);
  }
  if (!rpc || rpc.jsonrpc !== "2.0") return jsonResponse(rpcError(rpc && rpc.id, -32600, "Invalid Request"), 400);
  if (!rpc.method) return jsonResponse(rpcError(rpc.id, -32600, "Invalid Request"), 400);
  if (rpc.id === undefined || rpc.id === null) {
    return empty(202, {"access-control-allow-origin": "*"});
  }
  const modern = isModernMcp(request, rpc);
  if (rpc.method === "server/discover") {
    return jsonResponse({
      jsonrpc: "2.0",
      id: rpc.id,
      result: {
        cacheScope: "public",
        capabilities: {tools: {listChanged: false}},
        resultType: "complete",
        supportedVersions: ["2026-07-28"],
        ttlMs: 0,
        _meta: {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}}
      }
    });
  }
  if (rpc.method === "initialize") {
    const offered = rpc.params && rpc.params.protocolVersion;
    const protocolVersion = offered === "2025-11-25" || offered === "2025-06-18" || offered === "2025-03-26" || offered === "2024-11-05" ? offered : "2025-11-25";
    return jsonResponse({
      jsonrpc: "2.0",
      id: rpc.id,
      result: {
        protocolVersion,
        capabilities: {tools: {listChanged: false}},
        serverInfo: {name: "Parts Desk by Neomorphic", version: "1.0.0"}
      }
    });
  }
  if (rpc.method === "ping") {
    const result = modern ? {resultType: "complete"} : {};
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result});
  }
  if (rpc.method === "tools/list") {
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result: mcpToolsResult(modern)});
  }
  if (rpc.method === "tools/call") {
    const name = rpc.params && rpc.params.name;
    const headerName = request.headers.get("mcp-name");
    if (headerName && name && headerName !== name) {
      return jsonResponse(rpcError(rpc.id, -32020, "mcp-name header does not match the request body's 'name' parameter"), 400);
    }
    const args = (rpc.params && rpc.params.arguments) || {};
    let record;
    if (name === "get_catalog") record = handlePayload({catalog: args.catalog}, origin);
    else if (name === "get_part") record = handlePayload({part_id: args.part_id}, origin);
    else if (name === "get_parts_kit") record = kitRecord(origin);
    else return jsonResponse(rpcError(rpc.id, -32601, "Unknown tool"), 200);
    count("mcp", record, request);
    recordSuccess(env, request, "mcp", record, gate);
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result: mcpCallResult(record, modern)});
  }
  return jsonResponse(rpcError(rpc.id, -32601, "Method not found"), 200);
}

async function route(request, env) {
  const gate = {wrote: false};
  if (request.method === "OPTIONS") {
    return empty(204, {
      "access-control-allow-origin": "*",
      "access-control-allow-headers": "content-type, accept, a2a-version, mcp-protocol-version, mcp-method, mcp-name, x-pilot-traffic",
      "access-control-allow-methods": "GET, HEAD, POST, OPTIONS"
    });
  }
  const url = new URL(request.url);
  const path = url.pathname;
  const origin = canonicalOrigin(request);
  const getLike = request.method === "GET" || request.method === "HEAD";

  const send = (response) => {
    if (request.method !== "HEAD") return response;
    return new Response(null, {status: response.status, headers: response.headers});
  };

  if (path === "/" && getLike) return send(jsonResponse(indexRecord(origin)));
  if (path === "/llms.txt" && getLike) return send(textResponse(llmsText(origin), 200, "text/plain; charset=utf-8"));
  if (path === "/.well-known/agent-card.json" && getLike) return send(jsonResponse(cardRecord(origin)));
  if (path === "/.well-known/agent-registration.json" && getLike) return send(jsonResponse(registrationRecord(origin)));
  if (path === "/v1/kit" && getLike) {
    const result = kitRecord(origin);
    if (request.method === "GET") recordSuccess(env, request, "get", result, gate);
    return send(jsonResponse(result));
  }
  if (path === "/v1/offers" && getLike) {
    if (request.method === "GET") recordSuccess(env, request, "get", CACHE.offers, gate);
    return send(jsonResponse(CACHE.offers));
  }
  if (path === "/v1/usage" && getLike) return send(jsonResponse(usageRecord()));
  if (path === "/v1/parts/so101" && getLike) {
    const result = CACHE.catalogs.so101;
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result));
  }
  if (path === "/v1/parts/openarm" && getLike) {
    const result = CACHE.catalogs.openarm;
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result));
  }
  if (path.startsWith("/v1/parts/") && getLike) {
    const partId = decodeURIComponent(path.slice("/v1/parts/".length));
    if (!partId || partId.length > 64) {
      return send(jsonResponse({
        ok: false,
        error: "invalid_input",
        reason: "Send a catalog name or a public part identifier.",
        examples: CACHE.examples
      }, 400));
    }
    const result = lookup(partId);
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result, result.ok ? 200 : 404));
  }
  if (path === "/a2a") return handleA2A(request, url, origin, env, gate);
  if (path === "/mcp") return handleMcp(request, origin, env, gate);
  return send(jsonResponse({ok:false, error:"not_found", reason:"Use GET / for the public calls."}, 404));
}

export default {
  async fetch(request, env) {
    try {
      return await route(request, env);
    } catch (err) {
      return jsonResponse({ok:false, error:"invalid_input", reason:"Send a catalog name or a public part identifier."}, 400);
    }
  }
};
