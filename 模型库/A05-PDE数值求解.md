---
name: PDE 数值求解
code: A05
description: "A2 机理题的求解器篇：热传导/扩散/对流/波动方程的显式与隐式格式、稳定性条件、边界条件处理、网格无关性与收敛阶验证，含可直接运行的 numpy 代码。"
tags: [PDE, 有限差分, CFL, Crank-Nicolson, 热传导, 对流扩散]
updated: 2026-11
---

# PDE 数值求解（有限差分）

## 1. 适用场景

题目含 temperature / diffusion / concentration / wave / plume，且区域是一维/二维规则域。若几何复杂（曲面、翼型）→ 用有限元/有限体积或商用求解器，并在论文声明；本篇给的是"能自己跑、能验证"的有限差分路线。

| 方程 | 形式 | 格式 | 稳定性 |
|---|---|---|---|
| 热传导 | `u_t = α u_xx` | FTCS 显式 | `r = αΔt/Δx² ≤ 0.5`（1D）/ `≤0.25`（2D） |
| 热传导（隐式） | 同上 | BTCS / Crank-Nicolson | 无条件稳定，CN 为二阶时间 |
| 对流-扩散 | `u_t + c u_x = D u_xx` | 迎风 + 中心差分 | `CFL = cΔt/Δx ≤ 1`；`Pe_cell = cΔx/D ≤ 2` 否则振荡 |
| 波动 | `u_tt = c² u_xx` | 显式中心 | `cΔt/Δx ≤ 1`（1D）/ `≤1/√2`（2D） |

## 2. 数学形式

**显式 FTCS**（1D）：

    u_i^{n+1} = u_i^n + r (u_{i+1}^n - 2u_i^n + u_{i-1}^n),   r = αΔt/Δx²

**Crank-Nicolson**（θ=1/2，二阶精度、无条件稳定）：

    (I - (r/2) A) u^{n+1} = (I + (r/2) A) u^n

`A` 为三对角二阶差分矩阵，用 Thomas 算法 `O(N)` 求解。

**边界条件**：Dirichlet 直接赋值；Neumann `∂u/∂n = q` 用虚拟节点 `u_{-1} = u_1 - 2Δx q`；Robin `-k∂u/∂n = h(u - u_∞)` 代入同样的虚拟节点式。**边界写反是最高频错误**，务必用"稳态解析解"验一遍。

**收敛阶验证**：制造解 `u_exact = sin(πx)e^{-απ²t}`，加密 `Δx` 两次，误差比应接近 `2^p`（FTCS `p=1` 时间/`2` 空间，CN `p=2`）。

## 3. 求解与实现

```python
import numpy as np

def heat_1d_explicit(L=1.0, T=0.5, nx=101, alpha=1e-3, dt=None, u0=None):
    dx = L / (nx - 1)
    dt = dt or 0.4 * dx ** 2 / alpha          # 保证 r<=0.5，留安全系数
    r = alpha * dt / dx ** 2
    assert r <= 0.5, f"unstable: r={r:.3f}, reduce dt"
    nt = int(np.ceil(T / dt)); dt = T / nt; r = alpha * dt / dx ** 2
    x = np.linspace(0, L, nx)
    u = np.sin(np.pi * x) if u0 is None else u0(x).copy()
    u[0] = u[-1] = 0.0                         # Dirichlet
    for _ in range(nt):
        u[1:-1] += r * (u[2:] - 2 * u[1:-1] + u[:-2])
    return x, u, r

def thomas(a, b, c, d):
    """三对角求解：a 下对角、b 主对角、c 上对角、d 右端"""
    n = len(b); cp = np.zeros(n); dp = np.zeros(n)
    cp[0], dp[0] = c[0] / b[0], d[0] / b[0]
    for i in range(1, n):
        m = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / m
        dp[i] = (d[i] - a[i] * dp[i - 1]) / m
    x = np.zeros(n); x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x

def heat_1d_cn(L=1.0, T=0.5, nx=101, alpha=1e-3, nt=200):
    dx, dt = L / (nx - 1), T / nt
    r = alpha * dt / dx ** 2
    x = np.linspace(0, L, nx)
    u = np.sin(np.pi * x)
    u[0] = u[-1] = 0.0
    a = -r / 2 * np.ones(nx - 2)
    b = (1 + r) * np.ones(nx - 2)
    c = -r / 2 * np.ones(nx - 2)
    for _ in range(nt):
        d = (u[1:-1] + r / 2 * (u[2:] - 2 * u[1:-1] + u[:-2]))
        u[1:-1] = thomas(a, b, c, d)
    return x, u, r
```

```python
def heat_2d_explicit(nx=81, ny=81, alpha=1e-4, T=1.0, dt=None):
    dx = dy = 1.0 / (nx - 1)
    dt = dt or 0.2 * dx ** 2 / alpha            # r<=0.25
    r = alpha * dt / dx ** 2
    assert r <= 0.25, f"unstable: r={r:.3f}"
    nt = int(np.ceil(T / dt)); dt = T / nt; r = alpha * dt / dx ** 2
    u = np.zeros((ny, nx)); u[ny // 2, nx // 2] = 1.0    # 点源
    for _ in range(nt):
        u[1:-1, 1:-1] += r * (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2]
                              - 4 * u[1:-1, 1:-1])
    return u, r
```

## 4. 参数与调优

| 项 | 建议 | 理由 |
|---|---|---|
| 网格 `nx` | 51 / 101 / 201 三档做无关性 | 只跑一档说不清"准不准" |
| 时间步 | 显式取稳定上限的 0.4–0.8 倍 | 贴边上容易数值振荡 |
| 时间推进 | 定 `nt` 再反算 `dt`，避免 `dt` 不整除 `T` | 保证真正到 `T` |
| 边界 | Dirichlet/Neumann/Robin 逐条写清 | 边界反了，结果全错 |
| 验证 | 制造解 + 收敛阶 + 守恒量（能量/质量） | 三个都要 |
| 输出 | 云图 + 中心点时序曲线 + 误差表 | 只给云图信息量不足 |

## 5. 常见陷阱

- 显式格式不检查 `r`，结果高频振荡还解释成"物理波动"。
- `dt` 由 `T/nt` 反算后忘了重算 `r`，稳定性判断失效。
- Neumann 边界用一阶差分又不说明，整体精度掉到一阶。
- 二维热传导用 `r ≤ 0.5`（那是 1D 的），结果发散。
- 初始条件不连续（如阶跃）直接上中心差分，出现 Gibbs 振荡。
- 网格无关性只比较"看起来像"，不给相对误差数值。
- 把无量纲时间 `Fo` 与物理时间混着写，单位错乱。

## 6. 小结与延伸

论文骨架：方程与边界条件 → 离散格式与稳定性条件（给 `r`、`CFL`）→ 网格与时间步 → 收敛阶/守恒量验证 → 结果云图与时序 → 参数敏感性 → 适用边界。延伸：A04（无量纲化）、A06（参数反演）、A11（网格无关性）。
