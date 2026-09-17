import React from 'react';
import type { SystemOverview } from '../types';
import { Award, CheckCircle2, Layers, Cpu, Database } from 'lucide-react';

interface BenchmarksViewProps {
  overview: SystemOverview | null;
}

export const BenchmarksView: React.FC<BenchmarksViewProps> = ({ overview }) => {
  if (!overview) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-12 text-center text-slate-400">
        Loading benchmarks and architecture metadata...
      </div>
    );
  }

  const { model_benchmarks, features_count, total_matches } = overview;

  return (
    <div className="space-y-8">
      {/* Overview Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-card">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500/10 text-brand-400 border border-brand-500/20">
              <Award className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block">SOTA Architecture</span>
              <span className="text-sm font-bold text-white">Weighted Blend (v5d)</span>
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400 font-mono">
            Log Loss: <span className="text-emerald-400 font-bold">0.9861</span> (Beats Individual Models)
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-card">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <Cpu className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block">Neural Calibration</span>
              <span className="text-sm font-bold text-white">Temperature Scaling</span>
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400 font-mono">
            ECE: <span className="text-purple-400 font-bold">0.0292</span> (Well-Calibrated)
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-card">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block">Engineered Features</span>
              <span className="text-sm font-bold text-white">
                {features_count.conf_lineup_features} Features
              </span>
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400 font-mono">
            {features_count.pre_lineup_features} Pre-XI • {features_count.player_features} Player
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-card">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block">Dataset Breadth</span>
              <span className="text-sm font-bold text-white">
                {total_matches.toLocaleString()} Matches
              </span>
            </div>
          </div>
          <div className="mt-3 text-xs text-slate-400 font-mono">
            5 Seasons (2020-2025)
          </div>
        </div>
      </div>

      {/* Model Benchmark Comparison Table */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-card">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-base font-bold text-white m-0">
              Holdout Evaluation Benchmarks (Phase 5d Test Partition)
            </h2>
            <p className="text-xs text-slate-400">
              Comparative test performance against closing market baseline (Bet365 Odds)
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 font-mono uppercase tracking-wider">
                <th className="pb-3 pr-4">Model Architecture</th>
                <th className="pb-3 px-4">Log Loss</th>
                <th className="pb-3 px-4">Brier Score</th>
                <th className="pb-3 px-4">ECE</th>
                <th className="pb-3 px-4">Accuracy</th>
                <th className="pb-3 px-4">Macro F1</th>
                <th className="pb-3 px-4">Draw Recall</th>
                <th className="pb-3 pl-4">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono">
              {model_benchmarks.map((b) => {
                const isSOTA = b.model_name.includes('weighted_blend');
                const isMarket = b.model_name.includes('market');

                return (
                  <tr
                    key={b.model_name}
                    className={`hover:bg-slate-800/40 transition-colors ${
                      isSOTA ? 'bg-brand-500/5 font-semibold' : ''
                    }`}
                  >
                    <td className="py-3.5 pr-4">
                      <div className="flex items-center gap-2">
                        {isSOTA ? (
                          <span className="flex h-2 w-2 rounded-full bg-brand-400 shadow-[0_0_8px_rgba(96,165,250,0.8)]" />
                        ) : null}
                        <span className={isSOTA ? 'text-brand-300 font-bold' : isMarket ? 'text-amber-300' : 'text-slate-200'}>
                          {b.display_name}
                        </span>
                        {isSOTA ? (
                          <span className="rounded bg-brand-500/20 px-1.5 py-0.5 text-[10px] text-brand-300">
                            SOTA
                          </span>
                        ) : null}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-bold text-white">
                      {b.log_loss !== undefined && b.log_loss !== null ? b.log_loss.toFixed(4) : '—'}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      {b.brier_score !== undefined && b.brier_score !== null ? b.brier_score.toFixed(4) : '—'}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      {b.ece !== undefined && b.ece !== null ? b.ece.toFixed(4) : '—'}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      {b.accuracy_pct !== undefined && b.accuracy_pct !== null ? `${b.accuracy_pct.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      {b.macro_f1_pct !== undefined && b.macro_f1_pct !== null ? `${b.macro_f1_pct.toFixed(1)}%` : '—'}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={b.draw_recall_pct && b.draw_recall_pct > 15 ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                        {b.draw_recall_pct !== undefined && b.draw_recall_pct !== null ? `${b.draw_recall_pct.toFixed(1)}%` : '—'}
                      </span>
                    </td>
                    <td className="py-3.5 pl-4 text-slate-500 text-[11px]">
                      {b.notes || (isMarket ? 'Market Benchmark' : 'Standard partition')}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Deep Architecture Explanations */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
          <div className="flex items-center gap-2 text-brand-400 font-bold text-sm">
            <CheckCircle2 className="h-4 w-4" />
            <span>Multi-Model Diversity</span>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Combines tree-based gradient boosters (CatBoost, LightGBM, XGBoost) with deep ordinal neural nets (MatchOrdinalNet) to maximize error cancellation and capture non-linear tactical interactions.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
          <div className="flex items-center gap-2 text-purple-400 font-bold text-sm">
            <CheckCircle2 className="h-4 w-4" />
            <span>Probability Calibration</span>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Raw model logits are calibrated using Temperature Scaling (Vector/Platt scaling) on holdout validation data, reducing Expected Calibration Error (ECE) to ~0.029 so fair odds reflect true match frequencies.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2">
          <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm">
            <CheckCircle2 className="h-4 w-4" />
            <span>Dual Horizon Inference</span>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Adapts between Pre-Lineup (T-24h Expected XI based on rolling form and injury availability) and Confirmed Lineup (T-1h confirmed tactical scores, fatigue indices, and bench depth).
          </p>
        </div>
      </div>
    </div>
  );
};
