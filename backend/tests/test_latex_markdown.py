#!/usr/bin/env python3
"""Test script for LaTeX to Markdown conversion."""

import sys
import os

backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, backend_path)

from backend.services.latex_service import LaTeXParser

def test_latex_to_markdown():
    """Test LaTeX to Markdown conversion with various elements."""
    
    latex_content = r"""
\documentclass{article}
\usepackage{amsmath}
\usepackage{graphicx}

\title{Test Paper with Math and Figures}
\author{John Doe}
\date{2024}

\begin{document}

\maketitle

\begin{abstract}
This is a test abstract with inline math $E = mc^2$ and some text.
\end{abstract}

\section{Introduction}

This paper demonstrates the conversion of LaTeX to Markdown. We have inline math like $a^2 + b^2 = c^2$ and display math:

\begin{equation}
\int_0^\infty e^{-x^2} dx = \frac{\sqrt{\pi}}{2}
\end{equation}

We can also use align environment:

\begin{align}
f(x) &= x^2 \\
g(x) &= \frac{1}{x}
\end{align}

\section{Figures and Tables}

Here is a figure:

\begin{figure}[h]
\centering
\includegraphics[width=0.8\textwidth]{example-image.png}
\caption{This is an example figure}
\label{fig:example}
\end{figure}

And here is a table:

\begin{table}[h]
\centering
\caption{Sample Data Table}
\label{tab:data}
\begin{tabular}{|c|c|c|}
\hline
Name & Value & Unit \\
\hline
Item 1 & 100 & kg \\
Item 2 & 200 & m \\
Item 3 & 300 & s \\
\hline
\end{tabular}
\end{table}

\subsection{Text Formatting}

This text has \textbf{bold}, \textit{italic}, and \emph{emphasized} text.

\begin{itemize}
\item First item
\item Second item
\item Third item
\end{itemize}

\section{Conclusion}

We have demonstrated the conversion of various LaTeX elements to Markdown format.

\end{document}
"""
    
    parser = LaTeXParser()
    
    parsed = {
        'metadata': {
            'title': 'Test Paper with Math and Figures',
            'author': 'John Doe',
            'abstract': 'This is a test abstract with inline math $E = mc^2$ and some text.'
        },
        'content': latex_content,
        'placeholders': {},
        'figures': [
            {
                'caption': 'This is an example figure',
                'label': 'fig:example',
                'images': [
                    {
                        'path': 'example-image.png',
                        'width': '0.8\\textwidth',
                        'height': None
                    }
                ]
            }
        ],
        'tables': [
            {
                'caption': 'Sample Data Table',
                'label': 'tab:data'
            }
        ]
    }
    
    markdown = parser.to_markdown(parsed)
    
    print("=" * 80)
    print("Generated Markdown:")
    print("=" * 80)
    print(markdown)
    print("=" * 80)
    
    output_file = '/Users/duanshishi/git_repos/tools/ai_reading/test_output.md'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(markdown)
    
    print(f"\nMarkdown saved to: {output_file}")
    
    return markdown

if __name__ == '__main__':
    test_latex_to_markdown()
