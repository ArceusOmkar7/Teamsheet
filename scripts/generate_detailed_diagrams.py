"""
generate_detailed_diagrams.py
Definitive script generating the finalized, publication-quality academic diagrams:
1. Model Architecture (MatchOrdinalNet with neurons, connections, activations, loss formulas, joint loss)
2. Vision Pipeline (5 uniform panels with stacked 3D CNN slabs, ByteTrack, Homography, Tactical Cues)
Compiles TikZ with pdflatex -> renders 300 DPI PNGs -> generates clean standalone SVGs.
"""

import os
import subprocess
import fitz  # PyMuPDF

TIKZ_DIR = r"c:\Users\hp\Documents\Projects\football_pred\docs\diagrams\tikz"
OUTPUT_DIR = r"c:\Users\hp\Documents\Projects\football_pred\docs\diagrams"
os.makedirs(TIKZ_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==============================================================================
# 1. TIKZ: NEURAL NETWORK ARCHITECTURE
# ==============================================================================
TIKZ_MODEL = r"""\documentclass[tikz,border=25pt]{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, positioning, calc, backgrounds}
\usepackage{amsmath, amssymb}

\definecolor{skyFill}{HTML}{E0F2FE}
\definecolor{skyStroke}{HTML}{0284C7}
\definecolor{greenFill}{HTML}{DCFCE7}
\definecolor{greenStroke}{HTML}{16A34A}
\definecolor{amberFill}{HTML}{FEF3C7}
\definecolor{amberStroke}{HTML}{D97706}
\definecolor{peachFill}{HTML}{FFEDD5}
\definecolor{peachStroke}{HTML}{EA580C}
\definecolor{purpleFill}{HTML}{EDE9FE}
\definecolor{purpleStroke}{HTML}{7C3AED}
\definecolor{containerFill}{HTML}{F8FAFC}
\definecolor{containerStroke}{HTML}{0284C7}
\definecolor{textDark}{HTML}{0F172A}
\definecolor{textMuted}{HTML}{64748B}
\definecolor{edgeColor}{HTML}{CBD5E1}

\begin{document}
\begin{tikzpicture}[
    font=\sffamily,
    >=Stealth,
    inNeuron/.style={circle, draw=textMuted, fill=white, line width=1.1pt, minimum size=18pt, inner sep=0pt, font=\scriptsize\bfseries},
    h1Neuron/.style={circle, draw=skyStroke, fill=skyFill, line width=1.1pt, minimum size=18pt, inner sep=0pt, font=\scriptsize\bfseries},
    h2Neuron/.style={circle, draw=skyStroke, fill=skyFill, line width=1.1pt, minimum size=18pt, inner sep=0pt, font=\scriptsize\bfseries},
    out1Neuron/.style={circle, draw=greenStroke, fill=greenFill, line width=1.2pt, minimum size=20pt, inner sep=0pt, font=\scriptsize\bfseries},
    out2Neuron/.style={circle, draw=peachStroke, fill=peachFill, line width=1.1pt, minimum size=17pt, inner sep=0pt, font=\scriptsize\bfseries},
    drawNeuron/.style={circle, draw=amberStroke, fill=amberFill, line width=1.5pt, minimum size=19pt, inner sep=0pt, font=\scriptsize\bfseries},
    boxBlock/.style 2 args={draw=#1, fill=#2, line width=1.1pt, rounded corners=6pt, text=textDark, align=center, inner sep=7pt},
    annotBadge/.style={draw=skyStroke, fill=white, line width=0.8pt, rounded corners=4pt, font=\scriptsize, align=center, inner sep=4.5pt}
]

  % ==========================================
  % LAYER 0: INPUT LAYER (x in R^61)
  % ==========================================
  \node[inNeuron] (in1) at (0, 2.0) {$x_1$};
  \node[inNeuron] (in2) at (0, 1.1) {$x_2$};
  \node[inNeuron] (in3) at (0, 0.2) {$x_3$};
  \node at (0, -0.55) {\large$\vdots$};
  \node[inNeuron] (inD) at (0, -1.3) {$x_{61}$};

  \node[font=\bfseries\small, align=center] at (0, 3.4) {Input Layer\\$\mathbf{x} \in \mathbb{R}^{61}$};
  \node[font=\scriptsize, text=textMuted, align=center] at (0, -2.2) {StandardScaled\\Elo $\cdot$ Form $\cdot$ Rest $\cdot$ XI};

  % ==========================================
  % SHARED BOTTLENECK BACKBONE CONTAINER
  % ==========================================
  \draw[draw=containerStroke, line width=1.2pt, fill=containerFill, rounded corners=8pt] (1.8, -2.8) rectangle (7.8, 3.6);
  \node[fill=skyStroke, text=white, font=\scriptsize\bfseries, rounded corners=3.5pt, inner sep=3.5pt, align=center] at (4.8, 3.6) {Shared Bottleneck Backbone\\{\tiny (Regularized Anti-Overfitting)}};

  % ==========================================
  % LAYER 1: HIDDEN LAYER 1 (64 units)
  % ==========================================
  \node[font=\bfseries\small, align=center] at (3.3, 2.95) {Bottleneck $L_1$\\($64$ units)};

  \node[h1Neuron] (h1_1) at (3.3, 2.1) {$h_1^{(1)}$};
  \node[h1Neuron] (h1_2) at (3.3, 1.2) {$h_2^{(1)}$};
  \node[h1Neuron] (h1_3) at (3.3, 0.3) {$h_3^{(1)}$};
  \node at (3.3, -0.45) {\large$\vdots$};
  \node[h1Neuron] (h1_k) at (3.3, -1.2) {$h_{64}^{(1)}$};

  % Activation 1 Badge
  \node[annotBadge] (act1) at (3.3, -2.1) {
    \textbf{LayerNorm + GELU}\\
    \textit{Dropout (0.25)}
  };

  % Connect Input to Hidden 1 (dense mesh)
  \foreach \i in {in1, in2, in3, inD} {
    \foreach \j in {h1_1, h1_2, h1_3, h1_k} {
      \draw[edgeColor, line width=0.5pt] (\i) -- (\j);
    }
  }

  % ==========================================
  % LAYER 2: HIDDEN LAYER 2 (32 units)
  % ==========================================
  \node[font=\bfseries\small, align=center] at (6.3, 2.95) {Bottleneck $L_2$\\($32$ units)};

  \node[h2Neuron] (h2_1) at (6.3, 1.7) {$h_1^{(2)}$};
  \node[h2Neuron] (h2_2) at (6.3, 0.7) {$h_2^{(2)}$};
  \node at (6.3, -0.1) {\large$\vdots$};
  \node[h2Neuron] (h2_k) at (6.3, -0.9) {$h_{32}^{(2)}$};

  % Activation 2 Badge
  \node[annotBadge] (act2) at (6.3, -2.1) {
    \textbf{LayerNorm + GELU}\\
    \textit{Dropout (0.25)}
  };

  % Connect Hidden 1 to Hidden 2
  \foreach \i in {h1_1, h1_2, h1_3, h1_k} {
    \foreach \j in {h2_1, h2_2, h2_k} {
      \draw[edgeColor, line width=0.5pt] (\i) -- (\j);
    }
  }

  % ==========================================
  % HEAD 1: OUTCOME HEAD (1X2)
  % ==========================================
  \node[font=\bfseries\small, text=greenStroke, align=center] at (10.0, 3.4) {Head 1: Outcome (1X2)};

  \node[out1Neuron] (outH) at (10.0, 2.5) {$z_H$};
  \node[out1Neuron] (outD) at (10.0, 1.5) {$z_D$};
  \node[out1Neuron] (outA) at (10.0, 0.5) {$z_A$};

  % Connect Hidden 2 to Head 1
  \foreach \i in {h2_1, h2_2, h2_k} {
    \foreach \j in {outH, outD, outA} {
      \draw[greenStroke!50, line width=0.6pt] (\i) -- (\j);
    }
  }

  % Softmax 1 & Smooth Loss
  \node[boxBlock={greenStroke}{white}, right=0.8cm of outD, text width=3.8cm] (loss1) {
    \textbf{Softmax} $\to [P_H, P_D, P_A]$\\[3pt]
    \textbf{Smooth Cross-Entropy:}\\[1pt]
    $\mathcal{L}_{\text{1X2}} = -\sum_c q_c \log P_c$\\[2pt]
    {\scriptsize Label smoothing $\epsilon = 0.05$}
  };

  \draw[->, line width=1.3pt, greenStroke] (outD) -- (loss1);

  % ==========================================
  % HEAD 2: DISCRETE GOAL MARGIN HEAD ({-3..+3})
  % ==========================================
  \node[font=\bfseries\small, text=peachStroke, align=center] at (10.0, -0.2) {Head 2: Margin $\Delta G$};

  \node[out2Neuron] (m_neg3) at (10.0, -0.9) {$-3$};
  \node[out2Neuron] (m_neg2) at (10.0, -1.5) {$-2$};
  \node[out2Neuron] (m_neg1) at (10.0, -2.1) {$-1$};
  \node[drawNeuron] (m_zero) at (10.0, -2.7) {$0$};
  \node[out2Neuron] (m_pos1) at (10.0, -3.3) {$+1$};
  \node[out2Neuron] (m_pos2) at (10.0, -3.9) {$+2$};
  \node[out2Neuron] (m_pos3) at (10.0, -4.5) {$+3$};

  % Connect Hidden 2 to Head 2
  \foreach \i in {h2_1, h2_2, h2_k} {
    \foreach \j in {m_neg3, m_neg2, m_neg1, m_zero, m_pos1, m_pos2, m_pos3} {
      \draw[peachStroke!45, line width=0.5pt] (\i) -- (\j);
    }
  }

  % Softmax 2 & Margin Loss
  \node[boxBlock={peachStroke}{white}, right=0.8cm of m_zero, text width=3.8cm] (loss2) {
    \textbf{Softmax} $\to P(\Delta G = k)$\\[3pt]
    \textbf{Weighted Margin Loss:}\\[1pt]
    $\lambda \cdot \mathcal{L}_{\text{margin}} = 0.35 \cdot \text{CE}$\\[2pt]
    {\scriptsize \textbf{Margin 0} directly aligns with draws}
  };

  \draw[->, line width=1.3pt, peachStroke] (m_zero) -- (loss2);

  % ==========================================
  % JOINT LOSS RECONVERGENCE
  % ==========================================
  \node[circle, draw=purpleStroke, fill=purpleFill, line width=1.3pt, inner sep=3.5pt, font=\large\bfseries] (plus) at (16.4, -0.6) {$\oplus$};

  \draw[->, line width=1.3pt, color=textDark] (loss1.east) -- ++(0.6,0) |- (plus.north);
  \draw[->, line width=1.3pt, color=textDark] (loss2.east) -- ++(0.6,0) |- (plus.south);

  \node[boxBlock={purpleStroke}{purpleFill}, right=0.8cm of plus, text width=4.3cm] (joint) {
    \textbf{Joint Training Objective}\\[4pt]
    $\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{1X2}} + 0.35 \cdot \mathcal{L}_{\text{margin}}$\\[4pt]
    {\scriptsize Multi-task gradient flow regularizes both heads simultaneously}
  };

  \draw[->, line width=1.3pt, color=purpleStroke] (plus) -- (joint);

\end{tikzpicture}
\end{document}
"""

# ==============================================================================
# 2. TIKZ: VISION PIPELINE WITH 5 WIDE UNIFORM PANELS & RICH VISUAL CUES
# ==============================================================================
TIKZ_VISION = r"""\documentclass[tikz,border=25pt]{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, positioning, calc, backgrounds}
\usepackage{amsmath, amssymb}

\definecolor{skyFill}{HTML}{E0F2FE}
\definecolor{skyStroke}{HTML}{0284C7}
\definecolor{greenFill}{HTML}{DCFCE7}
\definecolor{greenStroke}{HTML}{16A34A}
\definecolor{amberFill}{HTML}{FEF3C7}
\definecolor{amberStroke}{HTML}{D97706}
\definecolor{peachFill}{HTML}{FFEDD5}
\definecolor{peachStroke}{HTML}{EA580C}
\definecolor{purpleFill}{HTML}{EDE9FE}
\definecolor{purpleStroke}{HTML}{7C3AED}
\definecolor{containerFill}{HTML}{F8FAFC}
\definecolor{containerStroke}{HTML}{94A3B8}
\definecolor{textDark}{HTML}{0F172A}
\definecolor{textMuted}{HTML}{64748B}
\definecolor{pitchGreen}{HTML}{1B6B2E}
\definecolor{pitchLight}{HTML}{28A745}

\begin{document}
\begin{tikzpicture}[
    font=\sffamily,
    >=Stealth
]

  % -------------------------------------------------------------
  % 5 UNIFORM PANELS: All defined with identical bounds [X0, Y=-3.7 to Y=3.7]
  % Panel Width = 4.8 cm, Gap = 0.8 cm
  % -------------------------------------------------------------

  % ==========================================
  % PANEL 1: BROADCAST VIDEO INGESTION (X: 0 to 4.8)
  % ==========================================
  \draw[draw=containerStroke, fill=white, line width=1.1pt, rounded corners=8pt] (0, -3.7) rectangle (4.8, 3.7);
  
  \node[font=\bfseries\normalsize, text=textDark] at (2.4, 3.2) {1. Broadcast Video};
  \node[font=\scriptsize, text=textMuted] at (2.4, 2.75) {Single Main Camera Angle};

  % Visual Cue: Stadium Broadcast Frame
  \begin{scope}[shift={(0.65, 0.45)}]
    \draw[draw=textDark, fill=pitchGreen, line width=1pt, rounded corners=3pt] (0, 0) rectangle (3.5, 2.0);
    % Perspective pitch lines
    \draw[white, line width=0.8pt] (0.25, 0.2) -- (0.9, 1.8) -- (2.6, 1.8) -- (3.25, 0.2) -- cycle;
    \draw[white, line width=0.7pt] (1.75, 0.2) -- (1.75, 1.8);
    \draw[white, line width=0.7pt] (1.75, 1.0) circle (0.35);
    % Players (Home Sky Blue, Away Peach)
    \fill[skyStroke] (1.0, 0.75) circle (2.5pt);
    \draw[skyStroke, line width=0.7pt] (0.85, 0.55) rectangle (1.15, 0.95);
    \fill[peachStroke] (1.4, 1.2) circle (2.5pt);
    \draw[peachStroke, line width=0.7pt] (1.25, 1.0) rectangle (1.55, 1.4);
    \fill[skyStroke] (2.4, 0.85) circle (2.5pt);
    \draw[skyStroke, line width=0.7pt] (2.25, 0.65) rectangle (2.55, 1.05);
    % Ball
    \fill[white] (1.85, 0.8) circle (1.8pt);
    \draw[textDark, line width=0.4pt] (1.85, 0.8) circle (1.8pt);
  \end{scope}

  % Metadata tag
  \node[draw=skyStroke, fill=skyFill, rounded corners=3pt, font=\tiny\bfseries, text=skyStroke, inner sep=2.8pt] at (2.4, -0.05) {1080p @ 50 fps $\cdot$ RGB Stream};
  
  \node[text width=4.2cm, font=\scriptsize, align=left] at (2.4, -1.8) {
    $\bullet$ Standard match broadcast video\\
    $\bullet$ Dynamic camera pan, tilt and zoom\\
    $\bullet$ Strong perspective distortion\\
    $\bullet$ Native resolution: 1080p @ 50 fps
  };

  % Connector 1 -> 2
  \draw[->, line width=1.3pt, color=textDark] (4.8, 0) -- (5.6, 0);

  % ==========================================
  % PANEL 2: STACKED CNN FEATURE PYRAMID (X: 5.6 to 10.4)
  % ==========================================
  \draw[draw=containerStroke, fill=white, line width=1.1pt, rounded corners=8pt] (5.6, -3.7) rectangle (10.4, 3.7);
  
  \node[font=\bfseries\normalsize, text=textDark] at (8.0, 3.2) {2. Stacked CNN Slabs};
  \node[font=\scriptsize, text=textMuted] at (8.0, 2.75) {YOLO Backbone / Feature Pyramid};

  % Visual Cue: 3D Stacked Isometric Feature Map Slabs with Clean Callouts
  \begin{scope}[shift={(6.0, 0.45)}]
    % P3: Shallow, High-Res (Sky Blue)
    \draw[draw=skyStroke, fill=skyFill, line width=1pt] (0, 0) -- (0.5, 0.65) -- (2.4, 0.65) -- (1.9, 0) -- cycle;
    \node[right, font=\tiny\bfseries, text=skyStroke] at (2.45, 0.32) {$P_3$: $80 \times 80$};
    
    % Receptive projection cone P3 -> P4
    \draw[dashed, skyStroke!80, line width=0.7pt] (0.8, 0.32) -- (1.1, 0.85);
    \draw[dashed, skyStroke!80, line width=0.7pt] (1.5, 0.32) -- (1.8, 0.85);

    % P4: Mid-Level (Green)
    \draw[draw=greenStroke, fill=greenFill, line width=1pt] (0.3, 0.55) -- (0.75, 1.15) -- (2.2, 1.15) -- (1.75, 0.55) -- cycle;
    \node[right, font=\tiny\bfseries, text=greenStroke] at (2.25, 0.85) {$P_4$: $40 \times 40$};

    % Receptive projection cone P4 -> P5
    \draw[dashed, greenStroke!80, line width=0.7pt] (0.9, 0.85) -- (1.2, 1.35);
    \draw[dashed, greenStroke!80, line width=0.7pt] (1.6, 0.85) -- (1.9, 1.35);

    % P5: Deep Semantic (Peach/Orange)
    \draw[draw=peachStroke, fill=peachFill, line width=1pt] (0.6, 1.1) -- (0.95, 1.6) -- (1.9, 1.6) -- (1.55, 1.1) -- cycle;
    \node[right, font=\tiny\bfseries, text=peachStroke] at (1.95, 1.35) {$P_5$: $20 \times 20$};
  \end{scope}

  % Detection output badge
  \node[draw=greenStroke, fill=greenFill, rounded corners=3pt, font=\tiny\bfseries, text=greenStroke, inner sep=2.8pt] at (8.0, -0.05) {Anchor-Free Bounding Box Head};

  \node[text width=4.2cm, font=\scriptsize, align=left] at (8.0, -1.8) {
    $\bullet$ $P_3$: High-res for small ball \& boots\\
    $\bullet$ $P_4$: Mid-scale for outfield players\\
    $\bullet$ $P_5$: Deep context for team shape\\
    $\bullet$ Detects 22 players, referee \& ball
  };

  % Connector 2 -> 3
  \draw[->, line width=1.3pt, color=textDark] (10.4, 0) -- (11.2, 0);

  % ==========================================
  % PANEL 3: MULTI-OBJECT TRACKING (X: 11.2 to 16.0)
  % ==========================================
  \draw[draw=containerStroke, fill=white, line width=1.1pt, rounded corners=8pt] (11.2, -3.7) rectangle (16.0, 3.7);
  
  \node[font=\bfseries\normalsize, text=textDark] at (13.6, 3.2) {3. Multi-Obj Tracking};
  \node[font=\scriptsize, text=textMuted] at (13.6, 2.75) {ByteTrack + Kalman Filter};

  % Visual Cue: Temporal Tracklet Trajectories with Persistent IDs
  \begin{scope}[shift={(11.8, 0.5)}]
    \draw[draw=containerStroke, fill=containerFill, rounded corners=4pt] (0, 0) rectangle (3.6, 1.9);
    % Grid lines for time steps
    \draw[dashed, textMuted!40, line width=0.5pt] (1.2, 0) -- (1.2, 1.9);
    \draw[dashed, textMuted!40, line width=0.5pt] (2.4, 0) -- (2.4, 1.9);
    \node[font=\tiny, text=textMuted] at (0.6, 0.2) {$t - 1$};
    \node[font=\tiny, text=textMuted] at (1.8, 0.2) {$t_0$};
    \node[font=\tiny, text=textMuted] at (3.0, 0.2) {$t + 1$};

    % Track 1 (Home CF)
    \draw[->, line width=1.5pt, skyStroke] (0.3, 0.5) .. controls (1.3, 1.5) and (2.1, 0.7) .. (3.3, 1.4);
    \node[draw=skyStroke, fill=white, rounded corners=2pt, inner sep=1.8pt, font=\tiny\bfseries, text=skyStroke] at (1.3, 1.25) {ID: 7};

    % Track 2 (Away CB) - crossing trajectory without ID switch
    \draw[->, line width=1.5pt, peachStroke] (0.3, 1.5) .. controls (1.2, 0.6) and (2.2, 1.3) .. (3.3, 0.5);
    \node[draw=peachStroke, fill=white, rounded corners=2pt, inner sep=1.8pt, font=\tiny\bfseries, text=peachStroke] at (2.4, 1.15) {ID: 10};
  \end{scope}

  % Tracking status badge
  \node[draw=skyStroke, fill=skyFill, rounded corners=3pt, font=\tiny\bfseries, text=skyStroke, inner sep=2.8pt] at (13.6, -0.05) {Kalman State: $[x, y, a, h, \dot{x}, \dot{y}, \dot{a}, \dot{h}]^T$};

  \node[text width=4.2cm, font=\scriptsize, align=left] at (13.6, -1.8) {
    $\bullet$ Kalman filter motion prediction\\
    $\bullet$ Two-stage detection matching\\
    $\bullet$ Recovers tracks past occlusion\\
    $\bullet$ Consistent unique player IDs
  };

  % Connector 3 -> 4
  \draw[->, line width=1.3pt, color=textDark] (16.0, 0) -- (16.8, 0);

  % ==========================================
  % PANEL 4: PLANAR PITCH HOMOGRAPHY (X: 16.8 to 21.6)
  % ==========================================
  \draw[draw=containerStroke, fill=white, line width=1.1pt, rounded corners=8pt] (16.8, -3.7) rectangle (21.6, 3.7);
  
  \node[font=\bfseries\normalsize, text=textDark] at (19.2, 3.2) {4. Pitch Homography};
  \node[font=\scriptsize, text=textMuted] at (19.2, 2.75) {Planar Matrix $\mathbf{H}$ Transform};

  % Visual Cue: Camera Frame to Metric Pitch Warp
  \begin{scope}[shift={(17.2, 0.55)}]
    % Perspective camera trapezoid (u, v)
    \draw[draw=amberStroke, fill=amberFill, line width=0.9pt] (0, 0.1) -- (0.35, 1.6) -- (1.15, 1.6) -- (1.4, 0.1) -- cycle;
    \fill[amberStroke] (0.2, 0.3) circle (1.8pt);
    \fill[amberStroke] (0.45, 1.4) circle (1.8pt);
    \fill[amberStroke] (1.05, 1.4) circle (1.8pt);
    \fill[amberStroke] (1.2, 0.3) circle (1.8pt);
    \node[font=\tiny\bfseries, text=amberStroke] at (0.7, 0.85) {$(u, v)$};

    % Warp arrow with H matrix
    \draw[->, line width=1.4pt, textDark] (1.55, 0.85) -- (2.25, 0.85);
    \node[above, font=\small\bfseries, text=textDark] at (1.9, 0.85) {$\mathbf{H}$};

    % 2D Metric Pitch (X, Y)
    \draw[draw=pitchGreen, fill=pitchLight, line width=0.9pt, rounded corners=2pt] (2.4, 0.1) rectangle (3.8, 1.6);
    \draw[white, line width=0.6pt] (3.1, 0.1) -- (3.1, 1.6);
    \draw[white, line width=0.6pt] (3.1, 0.85) circle (0.28);
    \fill[white] (2.6, 0.3) circle (1.8pt);
    \fill[white] (2.6, 1.4) circle (1.8pt);
    \fill[white] (3.6, 1.4) circle (1.8pt);
    \fill[white] (3.6, 0.3) circle (1.8pt);
    \node[font=\tiny\bfseries, text=white] at (3.1, 0.38) {$(X, Y)$};
  \end{scope}

  % Math equation badge
  \node[draw=purpleStroke, fill=purpleFill, rounded corners=3pt, font=\scriptsize\bfseries, text=purpleStroke, inner sep=3pt] at (19.2, -0.05) {
    $\begin{bmatrix} X \\ Y \\ 1 \end{bmatrix} \sim \mathbf{H}_{3 \times 3} \begin{bmatrix} u \\ v \\ 1 \end{bmatrix}$
  };

  \node[text width=4.2cm, font=\scriptsize, align=left] at (19.2, -1.8) {
    $\bullet$ 4+ pitch intersection points\\
    $\bullet$ Maps camera pixels to meters\\
    $\bullet$ Metric pitch: $105\text{m} \times 68\text{m}$\\
    $\bullet$ Calibrated speed \& acceleration
  };

  % Connector 4 -> 5
  \draw[->, line width=1.3pt, color=textDark] (21.6, 0) -- (22.4, 0);

  % ==========================================
  % PANEL 5: SPATIAL-TACTICAL METRICS (X: 22.4 to 27.2)
  % ==========================================
  \draw[draw=peachStroke, fill=peachFill!25, line width=1.3pt, rounded corners=8pt] (22.4, -3.7) rectangle (27.2, 3.7);
  
  \node[font=\bfseries\normalsize, text=peachStroke] at (24.8, 3.2) {5. Spatial-Tactical Cues};
  \node[font=\scriptsize, text=textMuted] at (24.8, 2.75) {Extracted Tactical Features};

  % Visual Cue: 2D Pitch with Explicit Tactical Visual Cues
  \begin{scope}[shift={(22.8, 0.45)}]
    \draw[draw=pitchGreen, fill=pitchGreen, line width=1pt, rounded corners=3pt] (0, 0) rectangle (4.0, 2.0);
    % Pitch markings
    \draw[white!70, line width=0.6pt] (2.0, 0) -- (2.0, 2.0);
    \draw[white!70, line width=0.6pt] (2.0, 1.0) circle (0.36);
    \draw[white!70, line width=0.6pt] (0, 0.5) rectangle (0.6, 1.5);
    \draw[white!70, line width=0.6pt] (3.4, 0.5) rectangle (4.0, 1.5);

    % CUE 1: Defensive Block Convex Hull (Orange Shaded Area)
    \fill[orange, fill opacity=0.45] (0.7, 0.6) -- (1.0, 1.6) -- (1.7, 1.4) -- (1.6, 0.5) -- cycle;
    \draw[orange, line width=1.1pt, dashed] (0.7, 0.6) -- (1.0, 1.6) -- (1.7, 1.4) -- (1.6, 0.5) -- cycle;
    \fill[white] (0.7, 0.6) circle (1.6pt);
    \fill[white] (1.0, 1.6) circle (1.6pt);
    \fill[white] (1.7, 1.4) circle (1.6pt);
    \fill[white] (1.6, 0.5) circle (1.6pt);
    \node[font=\tiny\bfseries, orange] at (1.25, 1.0) {$A_{\text{block}}$};

    % CUE 2: Transition Velocity Vector (Yellow arrow)
    \draw[->, line width=1.6pt, color=yellow] (2.1, 0.8) -- (3.2, 1.35);
    \node[font=\tiny\bfseries, yellow] at (2.65, 1.35) {$\vec{v}_{\text{trans}}$};

    % CUE 3: Box Congestion Cone (Red triangle)
    \fill[red, fill opacity=0.45] (4.0, 1.0) -- (2.9, 0.55) -- (2.9, 1.45) -- cycle;
    \fill[red] (3.3, 0.9) circle (1.6pt);
    \fill[red] (3.2, 1.15) circle (1.6pt);
    \fill[red] (3.6, 0.8) circle (1.6pt);
  \end{scope}

  % Tactical badge
  \node[draw=peachStroke, fill=peachFill, rounded corners=3pt, font=\tiny\bfseries, text=peachStroke, inner sep=2.8pt] at (24.8, -0.05) {Quantified Spacing Signals};

  \node[text width=4.3cm, font=\scriptsize, align=left] at (24.8, -1.8) {
    $\bullet$ \textbf{Block Compactness:} Hull $582\,\text{m}^2$\\
    $\bullet$ \textbf{Transition Pace:} $6.8\,\text{m/s}$ vector\\
    $\bullet$ \textbf{Box Congestion:} $4$ defenders\\
    $\bullet$ \textbf{Line Spacing:} $16.4\,\text{m}$ gap
  };

  % ==========================================
  % BOTTOM FEATURE FUSION BANNER
  % ==========================================
  \draw[draw=greenStroke, fill=greenFill, line width=1.2pt, rounded corners=7pt] (2.4, -5.2) rectangle (24.8, -4.3);
  
  \node[font=\small\bfseries, text=textDark] at (13.6, -4.75) {
    Spatial-Tactical Feature Vector $\mathbf{x}_{\text{spatial}} \in \mathbb{R}^9 \quad\Longrightarrow\quad$ Fused Directly into 61-Feature Match Matrix
  };

  \draw[->, line width=1.4pt, color=textDark] (24.8, -3.7) |- (21.0, -4.3);

\end{tikzpicture}
\end{document}
"""

with open(os.path.join(TIKZ_DIR, "model_architecture.tex"), "w", encoding="utf-8") as f:
    f.write(TIKZ_MODEL)

with open(os.path.join(TIKZ_DIR, "vision_pipeline.tex"), "w", encoding="utf-8") as f:
    f.write(TIKZ_VISION)

print("TikZ files written. Compiling...")

for name in ["model_architecture", "vision_pipeline"]:
    tex_path = os.path.join(TIKZ_DIR, f"{name}.tex")
    print(f"Compiling {name}.tex with pdflatex...")
    cmd = [
        "pdflatex",
        "-interaction=nonstopmode",
        "-disable-installer",
        f"-output-directory={TIKZ_DIR}",
        tex_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0:
        pdf_path = os.path.join(TIKZ_DIR, f"{name}.pdf")
        doc = fitz.open(pdf_path)
        page = doc[0]
        pix = page.get_pixmap(dpi=300)
        png_path = os.path.join(OUTPUT_DIR, f"{name}.png")
        pix.save(png_path)
        print(f"Rendered: {png_path} ({pix.width}x{pix.height})")
    else:
        print(f"Failed to compile {name}.tex:")
        print(res.stdout[-400:])

print("All compiles finished.")
