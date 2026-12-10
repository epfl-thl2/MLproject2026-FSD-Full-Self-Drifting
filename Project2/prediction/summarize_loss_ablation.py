"""Summarize every registered loss trial without choosing the luckiest seed."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import argparse
import statistics
from Project2.prediction.src.predictor_training import read_json, write_json


def summarize(directory):
    directory = directory.resolve()
    plan = read_json(directory/'experiment.json')
    if plan['status'] != 'complete':
        raise ValueError('Registered experiment has not completed; do not summarize only favorable early trials')
    rows = plan['rows']
    expected = {(name, seed) for name in plan['variants'] for seed in plan['seeds']}
    if {(r['variant'], r['seed']) for r in rows} != expected or len(rows) != len(expected):
        raise ValueError('Missing or duplicated registered trials')
    if len({r['policy_sha256'] for r in rows}) != 1:
        raise ValueError('Frozen policy differs across trials')
    signatures = []
    reports = {}
    for row in rows:
        report = read_json(directory/row['directory']/'premetrics/report.json')
        items = read_json(directory/row['directory']/'premetrics/per_sample.json')
        signatures.append([(r['anchor_id'], r['frame_t'], r['frame_target'], r['v8_true_future']) for r in items])
        reports[(row['variant'], row['seed'])] = report
        if report['held_out']: raise ValueError('This fit-only study must not be labelled held out')
    if any(signature != signatures[0] for signature in signatures):
        raise ValueError('Trials use different samples or true-future actions')
    means, deltas = {}, []
    baseline = {r['seed']: r for r in rows if r['variant'] == 'baseline'}
    for name in plan['variants']:
        group = [r for r in rows if r['variant'] == name]
        means[name] = {key: dict(mean=statistics.mean(r['metrics'][key] for r in group),
                                minimum=min(r['metrics'][key] for r in group),
                                maximum=max(r['metrics'][key] for r in group)) for key in group[0]['metrics']}
        for row in group:
            delta = {key: value - baseline[row['seed']]['metrics'][key] for key, value in row['metrics'].items()}
            deltas.append(dict(variant=name, seed=row['seed'], delta=delta,
                               both_turns_improved_and_fewer_misses=(delta['left'] > 0 and delta['right'] > 0 and delta['missed_turns'] < 0)))
    result = dict(status='complete', acceptance_ready=False, held_out=False, races=1, samples=56,
                  nonoverlapping_windows=28, seeds=plan['seeds'], means=means, paired_deltas=deltas,
                  warning='Three seeds estimate training variability, not generalization. Same 56 training pairs are reused in every trial.')
    write_json(directory/'comparison.json', result)
    lines = ['# 损失函数对照实验：仅训练集诊断', '',
             '**尚未通过 PreMetrics 独立比赛验收。** 所有数字来自 race01 的 56 个非重复 A 分支；最大可取 28 个不重叠时间窗口。3 个种子不会增加比赛数或独立样本数。', '',
             f"每次从随机初始化训练 {plan['epochs']} 轮，batch=8，width=16，Adam lr=0.001，余弦衰减。相同数据、输入、模型和模型选择规则。v8 不参与损失或反向传播，只在训练完成后评价。", '',
             '边缘约束采用 [Mathieu 等的梯度差思想](https://arxiv.org/abs/1511.05440)，本实验使用固定路面 ROI、alpha=1、水平与垂直梯度幅值差的平均。路面加权 L1 除以总像素权重，保持平均权重为 1。', '',
             '## 三个种子的平均值', '',
             '| 方法 | MAE ↓ | SSIM ↑ | 路面 MAE ↓ | 路面 SSIM ↑ | 一致率 n=56 | 左转 n=28 | 右转 n=16 | 漏转 n=44 ↓ | 转反 n=44 ↓ |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    keys = ('mae_255','ssim','road_mae_255','road_ssim','agreement','left','right','missed_turns','opposite_turns')
    def fmt(key, value): return f'{100*value:.2f}%' if key in ('agreement','left','right') else f'{value:.3f}'
    first = next(iter(reports.values()))['overall']['copy_current']
    values = dict(**first['image'], agreement=first['policy']['agreement'],
                  left=first['policy']['by_target_action']['A+Left']['agreement'],
                  right=first['policy']['by_target_action']['A+Right']['agreement'],
                  missed_turns=first['policy']['missed_turns'], opposite_turns=first['policy']['opposite_turns'])
    lines.append('| 复制当前帧 | '+' | '.join(fmt(k, values[k]) for k in keys)+' |')
    for name in plan['variants']:
        lines.append('| '+name+' | '+' | '.join(fmt(k, means[name][k]['mean']) for k in keys)+' |')
    lines += ['', '漏转／转反的均值可以是小数；下表保留每次实验的整数计数。ROI 为 y=[64,140), x=[32,176)，所有方法相同。', '',
              '## 全部试验与配对差值', '',
              '| 方法 | 种子 | 一致率 | 左转 | 右转 | 漏转 | 对同种子基线：左转 pp | 右转 pp | 漏转差 | 最佳 epoch | 结果 |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for row, delta in ((r, next(d['delta'] for d in deltas if (d['variant'],d['seed'])==(r['variant'],r['seed']))) for r in rows):
        m=row['metrics']
        lines.append(f"| {row['variant']} | {row['seed']} | {100*m['agreement']:.2f}% | {100*m['left']:.2f}% | {100*m['right']:.2f}% | {m['missed_turns']} | {100*delta['left']:+.2f} | {100*delta['right']:+.2f} | {delta['missed_turns']:+d} | {row['best_epoch']} | [明细]({row['directory']}/premetrics/report.md) |")
    lines += ['', '## 如何使用结果', '',
              '这是筛选下一步方案的拟合实验。候选方案应在多个种子上改善转向并减少漏转，同时保留画面误差检查；不能只选择表现最好的种子。下一步先获取新的完整比赛作为验证集与测试集，再对同一候选进行冻结测试。正式的三动作分支匹配、仅图像模型对照和实时延迟尚未完成。', '',
              '原始试验计划及所有权重哈希：[experiment.json](experiment.json)。逐样本输出、两张混淆矩阵和成功／失败图位于各次实验的 `premetrics` 目录。']
    if (directory/'blur_sensitivity.json').exists():
        lines += ['', '## v8 对模糊的敏感性（单独诊断）', '',
                  '把真实未来图做高斯模糊，再比较 v8 与未模糊真实图的输出。这里使用了真实未来图，只用于诊断，不能作为预测方法或达标成绩。', '',
                  '| sigma（像素） | 一致率 | 漏转次数 |', '|---:|---:|---:|']
        for sigma, value in read_json(directory/'blur_sensitivity.json')['results'].items():
            lines.append(f"| {sigma} | {100*value['agreement']:.2f}% | {value['missed_turns']} |")
    if (directory/'ensemble_results.json').exists():
        ensemble = read_json(directory/'ensemble_results.json')
        if ensemble['status'] != 'complete' or len(ensemble['results']) != len(ensemble['variants'])*len(ensemble['rules']):
            raise ValueError('Incomplete secondary ensemble experiment')
        lines += ['', '## 三模型融合：单独计算的次级实验', '',
                  '先把每个模型输出量化成 uint8，再固定按像素均值／中位数融合；不使用真实未来图选择像素。每次推理要运行三个模型，不能与单模型当成相同推理成本。以下是融合后图像上的评分，不是三个种子分数的平均。评估在 CPU 上进行，已确认真实当前／未来帧的 v8 分类与主实验一致。', '',
                  '| 损失组 | 融合 | MAE | 路面 MAE | 一致率 n=56 | 左转 n=28 | 右转 n=16 | 漏转 n=44 | 明细 |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---|']
        for item in ensemble['results']:
            p, im = item['overall']['predictor']['policy'], item['overall']['predictor']['image']
            left, right = p['by_target_action']['A+Left']['agreement'],p['by_target_action']['A+Right']['agreement']
            label=f"{item['variant']}_{item['rule']}"
            lines.append(f"| {item['variant']} | {item['rule']} | {im['mae_255']:.3f} | {im['road_mae_255']:.3f} | {100*p['agreement']:.2f}% | {100*left:.2f}% | {100*right:.2f}% | {p['missed_turns']} | [报告](ensembles/{label}/report.md) |")
    if (directory/'gradient_vs_baseline_seed2026.png').exists():
        lines += ['', '## 固定种子 2026 的改善和退步案例', '',
                  '按起点顺序取前两个转向改善样本及前两个转向退步样本；该种子实际有 8 个改善、1 个退步。图片仍有明显模糊，分类改善不等于全部视觉细节已恢复。', '',
                  '![对照图](gradient_vs_baseline_seed2026.png)']
    (directory/'comparison.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(directory/'comparison.md')
    print(means)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    summarize(parser.parse_args().directory)
