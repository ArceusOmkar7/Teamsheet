import React from 'react';
import type { SystemOverview } from '../types';

interface BenchmarksViewProps {
  overview: SystemOverview | null;
}

export const BenchmarksView: React.FC<BenchmarksViewProps> = ({ overview }) => {
  if (!overview) {
    return (
      <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-12 text-center text-[#FAFAF7]/60 text-xs">
        Loading model benchmark metrics and architecture specifications...
      </div>
    );
  }

  const { model_benchmarks, features_count, total_matches } = overview;

  return (
    <div className="space-y-6">
      {/* Overview Metrics: Plain Labeled Rows Table (Replacing the 4-card icon grid) */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <h2 className="text-lg font-bold text-[#FAFAF7] m-0">
          Model performance summary
        </h2>
        <p className="text-xs text-[#FAFAF7]/65 mt-0.5 mb-4">
          Core architecture benchmarks from walk-forward testing on holdout Premier League fixtures.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-[#FAFAF7]/15 text-[#FAFAF7]/60">
                <th className="py-2 pr-4 font-normal">Component</th>
                <th className="py-2 px-4 font-normal">Primary specification</th>
                <th className="py-2 px-4 font-normal text-right">Holdout metric</th>
                <th className="py-2 pl-4 font-normal">Calibration note</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FAFAF7]/10">
              <tr>
                <td className="py-3 pr-4 font-bold text-[#FAFAF7]">Production model</td>
                <td className="py-3 px-4 text-[#FAFAF7]/80">Weighted ensemble (CatBoost, XGBoost, MatchOrdinalNet)</td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">0.9861 log loss</td>
                <td className="py-3 pl-4 text-[#FAFAF7]/70">Within 0.015 of closing Bet365 market benchmark</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-bold text-[#FAFAF7]">Probability calibration</td>
                <td className="py-3 px-4 text-[#FAFAF7]/80">Learned temperature scaling</td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">0.0292 ECE</td>
                <td className="py-3 pl-4 text-[#FAFAF7]/70">Low calibration error ensures reliable probabilities</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-bold text-[#FAFAF7]">Feature engineering</td>
                <td className="py-3 px-4 text-[#FAFAF7]/80">Pre-lineup ({features_count.pre_lineup_features}) and confirmed XI ({features_count.conf_lineup_features})</td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">{features_count.conf_lineup_features} features</td>
                <td className="py-3 pl-4 text-[#FAFAF7]/70">Leak-free expanding rolling statistics and dynamic Elo</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-bold text-[#FAFAF7]">Historical dataset</td>
                <td className="py-3 px-4 text-[#FAFAF7]/80">5 Premier League campaigns (2020/21–2024/25)</td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">{total_matches.toLocaleString()} matches</td>
                <td className="py-3 pl-4 text-[#FAFAF7]/70">Chronological walk-forward validation structure</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Model Benchmark Comparison Table */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <div className="border-b border-[#FAFAF7]/10 pb-4 mb-5">
          <h2 className="text-lg font-bold text-[#FAFAF7] m-0">
            Holdout evaluation benchmarks
          </h2>
          <p className="text-xs text-[#FAFAF7]/65 mt-0.5">
            Strict walk-forward evaluation on 2024/25 holdout fixtures compared against closing market odds.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#FAFAF7]/15 text-[#FAFAF7]/60">
                <th className="pb-3 pr-4 font-normal">Architecture</th>
                <th className="pb-3 px-4 font-normal text-right">Log loss</th>
                <th className="pb-3 px-4 font-normal text-right">Brier score</th>
                <th className="pb-3 px-4 font-normal text-right">Calibration error</th>
                <th className="pb-3 px-4 font-normal text-right">Accuracy</th>
                <th className="pb-3 px-4 font-normal text-right">Macro F1</th>
                <th className="pb-3 px-4 font-normal text-right">Draw recall</th>
                <th className="pb-3 pl-4 font-normal">Class</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FAFAF7]/10">
              {model_benchmarks.map((b) => {
                const isProduction = b.model_name.includes('weighted_blend');
                const isMarket = b.model_name.includes('market');
                const cleanDisplayName = b.display_name
                  .replace(/\s*\(SOTA Production\)/i, '')
                  .replace(/\(Temp Scaled\)/i, '(temperature scaled)')
                  .replace(/\(Baseline\)/i, '(market baseline)');

                return (
                  <tr
                    key={b.model_name}
                    className={`transition-colors ${
                      isProduction ? 'bg-[#1B4332]/40 font-bold' : 'hover:bg-[#19312c]'
                    }`}
                  >
                    <td className="py-3 pr-4">
                      <div className="flex items-center gap-2">
                        <span
                          className={
                            isProduction
                              ? 'text-[#FAFAF7] font-bold'
                              : isMarket
                              ? 'text-[#FAFAF7]/90 font-bold'
                              : 'text-[#FAFAF7]/80'
                          }
                        >
                          {cleanDisplayName}
                        </span>
                        {isProduction && (
                          <span className="text-[10px] text-[#FAFAF7]/60 font-normal">
                            (Production blend)
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                      {b.log_loss !== undefined && b.log_loss !== null ? b.log_loss.toFixed(4) : '—'}
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/80">
                      {b.brier_score !== undefined && b.brier_score !== null ? b.brier_score.toFixed(4) : '—'}
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/80">
                      {b.ece !== undefined && b.ece !== null ? b.ece.toFixed(4) : '—'}
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/80">
                      {b.accuracy_pct !== undefined && b.accuracy_pct !== null ? `${b.accuracy_pct.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/80">
                      {b.macro_f1_pct !== undefined && b.macro_f1_pct !== null ? `${b.macro_f1_pct.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/80">
                      {b.draw_recall_pct !== undefined && b.draw_recall_pct !== null
                        ? `${b.draw_recall_pct.toFixed(1)}%`
                        : '—'}
                    </td>
                    <td className="py-3 pl-4 text-[#FAFAF7]/60 text-[11px]">
                      {b.notes || (isMarket ? 'Market baseline' : 'Gradient boosted trees')}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Architecture Explanations in Clean Editorial Columns */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-5 space-y-2">
          <div className="font-bold text-xs text-[#FAFAF7]">
            Multi-model architecture
          </div>
          <p className="text-xs text-[#FAFAF7]/70 leading-relaxed">
            Combines tree-based gradient boosters (CatBoost, LightGBM, XGBoost) with deep ordinal neural networks to maximize error cancellation and capture non-linear tactical interactions.
          </p>
        </div>

        <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-5 space-y-2">
          <div className="font-bold text-xs text-[#FAFAF7]">
            Temperature scaling
          </div>
          <p className="text-xs text-[#FAFAF7]/70 leading-relaxed">
            Raw model logits are calibrated using temperature scaling on holdout validation data, reducing expected calibration error so fair odds reflect true match frequencies.
          </p>
        </div>

        <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-5 space-y-2">
          <div className="font-bold text-xs text-[#FAFAF7]">
            Dual horizon modeling
          </div>
          <p className="text-xs text-[#FAFAF7]/70 leading-relaxed">
            Adapts smoothly between pre-lineup expectations (24 hours before kick-off based on availability) and confirmed starting line-up metrics (1 hour before kick-off with starter fatigue).
          </p>
        </div>
      </div>
    </div>
  );
};
