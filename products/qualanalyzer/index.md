Max Lu · https://max-lu.com/products/qualanalyzer/ · Updated 6 December 2026

![LLM QualAnalyzer icon](https://max-lu.com/products/qualanalyzer/logo/icon128.png)

# LLM QualAnalyzer

A free, open-source Chrome extension that brings LLM-powered qualitative
coding into Google Sheets, built for academic researchers.

[Install from the Chrome Web
Store](https://chromewebstore.google.com/detail/llm-qualanalyzer/ndadgbdohohicninakmhdnllknkbjggj)
[View source on GitHub](https://github.com/maxlvhao/llm_qual_analyzer)

## What it does

LLM QualAnalyzer lets researchers apply large language models to
qualitative data (interview transcripts, open-ended survey responses,
field notes) without leaving their existing workflow. You write your
coding prompt once, point the extension at a Google Sheet of data, and
it codes each row using the LLM provider of your choice.

It is designed for the realities of academic qualitative work:
reproducibility, transparent prompts, full control over which model is
used, and no third-party servers handling your data.

Ryan Ellegood, Rony Rodríguez-Ramírez, Sophie Blumert and I describe its
design in [Affording process auditability with
QualAnalyzer](https://arxiv.org/abs/2604.03820) (arXiv, 2026).

## How it works

1. Sign in with your Google account so the extension can read your Docs
   and read/write your Sheets.
2. Provide your own API key for OpenAI, Anthropic, OpenRouter, or run a
   local model through Ollama.
3. Define your coding prompt and pick the column of data to analyze.
4. Run the job. Results are written back to your Google Sheet, alongside
   the original data.

## Privacy

The extension does not send your data to any server operated by us. We
have no servers. Your prompts, results, and API keys stay in your
browser and your own Google Workspace. LLM requests go directly from
your browser to the provider you configured.

Read the full [privacy
policy](https://max-lu.com/products/qualanalyzer/privacy.html).

## Open source

The complete source code is published at
[github.com/maxlvhao/llm_qual_analyzer](https://github.com/maxlvhao/llm_qual_analyzer).
Issues and pull requests are welcome.

## Contact

Questions, bug reports, or feature requests:
[maxlvhao@gmail.com](mailto:maxlvhao@gmail.com) or open an issue on
GitHub.
