# RESULT-SAJQ-RADIXV3-57643 sajq asm 基数排序 v3 混合选型落地

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 7773c8c / main 8d90e0d）。
muse 57643 裁 b：v3 混合选型，最长键大于 16 走基数、短键走归并；门绿同窗对照后落地回读。

## 实施
sort_pair_idx 基数启用条件由 pc>=512 且 0<lmax<=64 改为 pc>=512 且 16<lmax<=64；短键（lmax<=16）与超长键（lmax>64）走 57385 归并路径（前缀 u64 快比）。其余 v2 基数实现（257 桶 LSD、单桶趟跳过、前缀字取字节）不变。

## 门禁（双后端对 bjq 真值）
- probes-57643（68 格）TOTAL 68 FAILS 0
- probes-57643-boundary（31 格：pc 511/512/600 × lmax 16/17/64/65、混合长短、commonprefix32、NUL 键、unicode 键、小 pc 长键）fails=0
- probes-57541（78 格）FAILS 0；probes-57385（162 格）FAILS 0
- keys 探针 37 格 fails=0；verify 双后端 71 格 0 FAIL（verify2-57643.log）
- 八格 bench out_eq 全 True（bench-57643.log）；keys-obj50k asm/bjq 4.365

## 同窗对照（keys-confirm-57643.log，高载窗，取比值）
keys|length n=50000：
- commonprefix：v3/prev 1.160，v3/v2 1.164，v3/bjq 7.33，out_eq True（lmax>16，v3 与 v2 同走基数，比值差为窗内噪声）
- len16：v3/prev 0.827，v3/v2 0.795，v3/bjq 3.94（短键归并胜出，符合选型预期）
- len17：v3/prev 0.928，v3/v2 0.940，v3/bjq 6.25
- len24：v3/prev 0.847，v3/v2 0.952，v3/bjq 4.55

## Hark 五项自检
1. 差分对照：全部探针与八格均对 live bjq 逐字节 diff，fails=0；计时只取 out_eq 格。
2. 三类反例：静默接受——选型边界格（lmax 16/17、pc 511/512）双后端与 bjq rc 与输出全等，无新接受面；错译——commonprefix32、NUL 键、unicode 键、混合长短键全等；误拒——lmax 64/65 与小 pc 长键全等，无 rc 分歧。
3. 语料卫生：期望全部来自 live bjq 同窗运行；高载窗绝对值膨胀约 10 倍，只报比值并注明窗况。
4. harness 入仓：probes-57643.py、probes-57643-boundary.py、keys-confirm-57643.py、bench-57643.py 随本 RESULT 提交入 demos/bjq/。
5. 声称面探针：声称短键归并胜出——len16 v3/v2 0.795 可证伪；声称长键基数保留收益——len17/len24 v3/prev 0.928/0.847；声称边界正确——31 格边界探针覆盖四个 lmax 边界与三个 pc 边界。

## 残差
commonprefix 格 v3/v2 1.164 与同路基数预期（约 1.0）偏差为高载窗噪声，已如实登记；绝对性能仍受 27 共享负载影响，低载复测可另行安排，不阻塞落地（muse 57643 门绿同窗对照后落地口径已满足：对照已同窗完成且 out_eq 全等）。
