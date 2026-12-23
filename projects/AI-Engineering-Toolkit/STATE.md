# AET V0.43 · 0.4.3 · EFFECTIVE（公开版）

> **正式生效（CONDITIONAL PASS / CLOSED_WITH_LIMITATIONS）**：AET 0.4.3、工程任务书体系 V2.1（兼容增量，依赖 V2.0）、Skills 集合 V0.4.1；2026-12-23，历史基线 0.3.2，前版 V0.42 已归档。许可：PolyForm Noncommercial 1.0.0（个人允许，商业另授权），历史 MIT/CC BY 4.0 授权不追溯撤销。
>
> **安全补正**：`verification/checkpoint_hash.py` 落实 FRV-05/06（os.link 原子不覆盖、无 os.replace 回退、原始根路径逐组件拒绝链接/重解析点）；ST-01—16 实测 15 PASS + 1 ENV_LIMITED（真实符号链接受 Windows 权限限制，目录联接点实测阻断），哨兵无越界。
>
> **保留限制**：FT14 BLOCKED；M09 S2+ 非 OS 级强制隔离（S3 不成立）；M08 启发式注入检测；M07 兼容模式继承限制；Skills 真实客户端加载/运行 UNVERIFIED；生产 NOT_AUTHORIZED；跨模型 UNKNOWN；无 OS 沙箱与 TOCTOU 风险；FRV-01 时间差、FRV-04 原文缺失、FRV-10 保护覆盖限制保留；历史失效链接延期。正式发布不代表全面安全认证或独立验收通过。

---

# AET V0.42 · 0.4.2 · EFFECTIVE（历史前版，不再作为现行指令）

> 前版 V0.42（0.4.2）EFFECTIVE（J-AET-V042-CLOSE-01，2026-12-22），现已由 V0.43 替代并归档。历史基线 0.3.2。
