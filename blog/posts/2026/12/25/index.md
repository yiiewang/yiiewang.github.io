# 分层排序算法：用依赖拓扑决定模块启动顺序

模块之间一旦用 `Provides()` 和 `Requires()` 声明依赖，初始化顺序就不该靠人肉维护。谁被依赖，谁先启动；这份顺序应该从依赖图里算出来，而不是写在某张会过期的全局清单里。

这套 **分层排序** 要解决三件事：排出合法启动顺序，提前挡掉缺依赖 / 循环依赖 / 重复提供服务，以及在某个模块 `Init` 失败时干净地回滚。

## 为什么不用注册顺序或手工排序

按注册顺序启动最省事，也最容易翻车。B 依赖 A，只要 B 比 A 先注册，A 还没初始化，B 就会撞上空服务。

手工维护全局顺序表同样不靠谱。模块一多，增删依赖时没人会同步改表；重复提供同一服务、循环依赖这类错误，也会被拖到运行时才炸。

DFS 后序也能得到拓扑序，但结果受邻居遍历顺序影响。不额外排序的话，同一张图每次输出的顺序都可能不同；测试里偶发失败，排查时只能干瞪眼。

分层排序把 `depth` 显式算出来，再用注册索引兜底同层顺序。结果确定、可复现，报错时还能直接指出哪些模块没排进去。

## 五步算法

先把模块抽象成五个方法：

```go
type Module interface {
    Name() string
    Provides() []string
    Requires() []string
    Init() error
    Close() error
}
```

`Provides` 是模块承诺对外注册的服务名，`Requires` 是它启动前必须已经就绪的服务名。后面所有步骤都围绕这两张表展开。

### 1\. 静态校验：坏图不进排序

排序之前先把声明本身检查一遍：

- 模块名唯一，重复注册直接报错。
- 每个模块的 `Provides` 不含空串，也不含重复项。
- 每个模块的 `Requires` 不含空串。
- 每个被声明的服务只能归属一个模块；两个模块抢同一个服务名，返回 `ErrDuplicateService`。
- `Requires` 引用的服务如果既没有模块提供、也不在外部预提供清单里，在装配阶段就报缺依赖。

这一步的价值是把配置错误变成启动早期的明确错误。等 `Init` 跑到一半才发现服务不存在，排查成本高得多。

### 2\. 计算每个模块的深度

把服务依赖翻译成模块依赖：模块 `m` 的 `Requires` 指向“提供该服务的模块”。如果某个依赖是外部预提供的基础设施，就当作已经就绪，不参与拓扑排序。

深度定义很直接：

\\\[ depth(m) = \\begin{cases} 0, & \\text{无 Requires，或依赖均为外部预提供服务} \\\\ 1 + \\max\\limits\_{d \\in Deps(m)} depth(d), & \\text{其他情况} \\end{cases} \\\]

代码上用三色标记递归计算，顺便就能发现环：

```go
func (p *plan) depth(i int) (int, error) {
    switch p.state[i] {
    case stateVisiting:
        return 0, ErrModuleCycle
    case stateDone:
        return p.depth[i], nil
    }

    p.state[i] = stateVisiting
    d := 0
    for _, svc := range p.mods[i].Requires() {
        j, ok := p.provider[svc]
        if !ok {
            continue // 外部预提供服务，不参与拓扑
        }
        sub, err := p.depth(j)
        if err != nil {
            return 0, err
        }
        if sub+1 > d {
            d = sub + 1
        }
    }

    p.state[i] = stateDone
    p.depth[i] = d
    return d, nil
}
```

`p.provider` 记录服务名到模块下标的映射。同一个服务被多个模块声明时，静态校验已经报 `ErrDuplicateService`，这里可以放心按一对一处理。

### 3\. 按 (depth, 注册索引) 升序排序

深度小的先启动；同一层的模块没有互相依赖，按注册索引升序，保持注册时的相对顺序。

```go
type entry struct {
    mod   Module
    index int
    depth int
}

sort.Slice(entries, func(i, j int) bool {
    if entries[i].depth != entries[j].depth {
        return entries[i].depth < entries[j].depth
    }
    return entries[i].index < entries[j].index
})
```

拿设计文档里的例子走一遍：按 A(无依赖)、C(无依赖)、D(Requires C)、B(Requires A) 的顺序注册。

| 模块 | 注册索引 | 依赖 | depth |
| :--- | :---: | :--- | :---: |
| A | 0 | 无 | 0 |
| C | 1 | 无 | 0 |
| D | 2 | C | 1 |
| B | 3 | A | 1 |

排序结果是 `A, C, D, B`。

注意不是直觉上的 `A, C, B, D`：D 和 B 的深度都是 1，同层比较注册索引，D 的索引是 2，排在索引为 3 的 B 前面。

> [!TIP]
>
> **确定性从哪来**
>
> `depth` 保证依赖在前，注册索引保证同层顺序固定。只要模块注册顺序不变，启动顺序就完全一致；测试断言和故障复现都不用碰运气。

### 4\. 环检测：不收敛就报错

如果 A 依赖 B、B 又依赖 A，深度递归永远收敛不到有限值。三色标记遇到回边就返回 `ErrModuleCycle`；也可以改用 Kahn 拓扑删除，删完还有剩余节点，同样说明存在环。

错误里要带上剩余模块列表，而不只是一个笼统的 “cycle detected”。剩余集合里可能有环上的节点，也可能有依赖它们的下游节点，列出来至少能直接定位排查范围。

### 5\. 启动期契约与失败清理

拓扑排序只保证顺序，不保证模块说到做到。一个模块声明 `Provides("db")`，`Init` 返回后注册表里却没有 `db`，必须立刻报 `ErrProvideMismatch`，不能继续启动下游。

```go
started := make([]Module, 0, len(order))
for _, m := range order {
    if err := m.Init(); err != nil {
        cleanup(started)
        return err
    }
    started = append(started, m)

    for _, svc := range m.Provides() {
        if !registry.Has(svc) {
            cleanup(started)
            return fmt.Errorf("%w: %s 未注册 %s", ErrProvideMismatch, m.Name(), svc)
        }
    }
}
```

失败时按 `Init` 的逆序清理已启动模块，先停下游再停上游。清理函数本身也要幂等：模块可能部分初始化后失败，回滚路径也可能被重复调用。

```go
func cleanup(started []Module) {
    for i := len(started) - 1; i >= 0; i-- {
        _ = started[i].Close() // Close 内部用 sync.Once 防重复关闭
    }
}
```

`Close` 的幂等放进模块或统一的包装器里，用 `sync.Once` 保证只执行一次。这样无论谁调、调几次，都不会出现关闭两次的 panic。

## 复杂度与取舍

设模块数为 \\(V\\)，依赖边数为 \\(E\\)。深度计算每个节点和每条边只访问一次，图遍历部分是 \\(O(V+E)\\)。

排序要看实现：用 `sort.Slice` 比较排序，整体是 \\(O(V+E+V\\log V)\\)。如果确实在意渐进复杂度，可以按 `depth` 分桶、桶内保持注册顺序，能做到 \\(O(V+E)\\)。模块数量通常不大，比较排序已经够用，但复杂度口径别算错。

| 方案 | 确定性 | 错误定位 | 主要问题 |
| :--- | :---: | :--- | :--- |
| 按注册顺序 | 低 | 差 | 依赖一换就出错 |
| 全局手工排序 | 高（人维护） | 差 | 容易过期，隐藏环 |
| DFS 后序 | 取决于遍历顺序 | 一般 | 同图输出可能不稳定 |
| (depth, 注册索引) | 高 | 好 | 需要显式处理层内顺序 |

这套思路不只适合模块骨架。小规模依赖注入容器、插件系统启动、配置加载链，本质都是同一张服务图：先静态校验，再拓扑排序，最后按契约初始化并在失败时逆序回滚。

## 注意事项

- 服务名唯一归属要在静态校验拦住，别让运行时注册表默默覆盖旧实现。
- 同层没有依赖边，按注册索引排序只是为了确定性，不代表它们之间有先后语义。
- :material-warning: 环检测的“剩余模块”可能包含被环拖住的下游模块，报错文案别只写一个环。
- :material-warning: 清理是逆序的，且必须幂等；清理失败单独记录，不要覆盖最初的 `Init` 错误。

## 小结

分层排序的本质不复杂：先把声明校验干净，把服务依赖折算成模块深度，再按 `(depth, 注册索引)` 排出确定顺序；无法收敛就是环，`Init` 后还要核对 `Provides` 是否履约，失败则逆序清理。

它比 DFS 后序多算了一个深度，换来的是确定性、可读的错误定位，以及“同层无依赖”这个清晰边界。启动顺序这种事，交给代码算，别交给记性。

---

*最后更新：2026-12-25*
