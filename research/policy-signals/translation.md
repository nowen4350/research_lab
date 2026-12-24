# Could local translation change the conclusion?

**Yes.** A fluent translation turned projects that secured a future grid connection into projects already connected. Both power figures survived. A number-only check would have missed the error.

For initial reading we can run a small model locally, preserve the original and route uncertain passages to a reader. Keep proposed, authorized, contracted, connected and operating as distinct states. Verify quantities, units, dates, exceptions and authority against the original before promoting a summary to an assumption. No external translation service was used.

## What the trial found

We selected seven Chinese and five French passages from the [register](records.json). The first four bilingual checks were the [party recommendations](https://english.news.cn/20251028/efbfd0c774fd4b1c8daeb741c0351431/20251028efbfd0c774fd4b1c8daeb741c0351431_XxjwshE000038_20251028_CBMFN0A001.docx), [State Council meeting](https://english.news.cn/20261016/aaca7fe4af5b4fbba1ce3a84439ab7f9/c.html), [APEC remarks](https://english.news.cn/20261119/27bb569faf3e497fb269237622f96dac/c.html) and [EDF announcement](https://www.edf.fr/en/the-edf-group/dedicated-sections/journalists/all-press-releases/data4-signs-agreement-with-edf-for-low-carbon-electricity-supply-to-its-data-centers-in-france). Compare the proposition across editions. A summary can condense or split a sentence. These are related accounts of the same event.

| Original decision point | Observed error without vocabulary help | With local terms |
| --- | --- | --- |
| [Fujian item 2](https://fgw.fj.gov.cn/ztzl/szfjzt/xzgfxwj/202603/t20260331_7117537.htm) | Both systems rendered 1年以上 as more than one year, losing the boundary case in our inclusive reading. The GPU called 上架率 an installation rate. | The GPU preserved at least one year, rack occupancy below 60% and the general-rule qualification. Verify the reporting convention [separately](fujian.md#which-racks-count). |
| [RTE in Île-de-France](https://www.rte-france.com/bases-electricite/consommation-electricite/essor-data-centers-france) | The GPU reported the projects above 9 GW as successfully connected. The CPU baseline preserved the distinction. | The GPU separated 640 MW connected from projects over 9 GW with a connection secured. |
| [Xi’s July question](https://cpc.people.com.cn/n1/2025/0717/c64387-40523654.html) and [the October executive review](https://www.news.cn/politics/leaders/20261016/d8969515718a4e518f4398f44797f552/c.html) | The CPU baseline rendered 算力 as calculus and lost the explicit electricity side of 算电协同. | The GPU retained the question about all provinces and named both computing capacity and electricity supply. |
| [EDF and Data4](https://www.edf.fr/groupe-edf/espaces-dedies/journalistes/tous-les-communiques-de-presse/data4-signe-un-accord-avec-edf-pour-l-approvisionnement-en-electricite-bas-carbone-de-ses-datacenters-en-france) | The GPU changed a fleet into one plant. | The GPU retained the fleet, 40 MW, twelve years, production risk and an estimated annual volume around 230 GWh. |
| [France insoumise communiqué](https://lafranceinsoumise.fr/2026/06/01/choose-france-macron-transforme-la-france-en-colonie-numerique-des-geants-mondiaux-de-lia/) | The GPU rendered open research as open-source research. | The GPU separated open research from free software. |

In the Ghana case the sources were already in English. Keeping accounts, active learners and completions apart still requires reading the definitions. No language model solves a missing link between observations.

## What was measured

The GPU engine was [Tencent Hy-MT2 1.8B](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF), Q6_K, through [llama.cpp build 13678](https://github.com/ggml-org/llama.cpp/releases/tag/b13678) using Vulkan. The runtime reported all 33 layers on one RTX 2080 Ti and about 1.5 GiB of model, context and compute buffers together. The CPU comparison used [Argos model packages](https://github.com/argosopentech/argospm-index), version 1.9 in the package metadata, with CTranslate2 4.6.0 and SentencePiece 0.2.1. Each excerpt went directly to the corresponding model. No document splitter or intermediary language was used. The models, hardware and decoding differ, so this comparison cannot isolate a hardware effect.

We read the raw outputs, then chose [eleven mappings](terms.json) for this sample. The [reader checks](translation_check.py) look for specific English markers on the six passages with matching terms. They were written after observing errors. The plain GPU run lacked five markers on four passages, the CPU baseline four markers on three passages and the GPU with terms none. Missing a marker asks for review. A valid paraphrase can miss it and a false statement can contain it. The other six passages act as unchanged-prompt controls. **These counts measure regression checks on the development set.** An accuracy estimate would require fresh documents, independent readers and a frozen scoring rule.

We kept six batches of twelve translations. The first plain GPU output and its repeat matched exactly. With the runtime’s default prompt cache the glossary run changed seven outputs for six changed prompts. The extra difference was in the Senegal commentary. In a paired rerun with prompt caching disabled, the six changed outputs matched the six changed prompts. The change in runtime conditions is a diagnostic, with too few runs to assign causation. The launcher disables prompt caching. We reran the glossary batch through the launcher and matched the saved output byte for byte on this machine. Different builds or hardware can vary.

## Replay and local use

The [input manifest](translation-inputs.json) lists passage boundaries, model and build digests, and saved output digests. Run `just verify-policy-signals` for public tests. Run `just verify-policy-translations .local` with twelve source editions under `.local/policy-signals/v1` and six private JSON batches under `.local/policy-signals/mt`. These are `cpu-clean`, `gpu`, `gloss`, `repeat`, `plain` and `terms`, each with a `.json` suffix. The last two are the paired runs with prompt caching off. Replay reconstructs inputs from the same normalized archive text, checks source and output hashes, verifies every source-to-output match and compares the changed rows. This requires no GPU or model download.

For new excerpts, [translate.py](translate.py) reads a single JSON object on standard input. Each key names one excerpt with `lang` set to `zh` or `fr` and `text` holding the original. Store that input beside the results. Each returned key has the input text digest and an English draft. The local GPU path expects the exact model file and extracted `llama-b13678` folder in the supplied directory. Verify the downloaded release archive and GGUF against the manifest. The launcher checks the model and server executable again, opens only a temporary Unix socket, issues one request at a time and stops its own process on exit. Use short passages. The context is 1,536 tokens and the reply limit is 256. A length stop fails the batch.

```sh
# From the lab root, with private inputs and the verified GPU files already present.
work=.local/policy-signals/mt
study=research/policy-signals
uv run --locked --offline python "$study/translation_check.py" .local --inputs > "$work/source-batch.json"
nice -n 16 python3 "$study/translate.py" --vulkan "$work" --terms < "$work/source-batch.json" > "$work/fresh.json"
uv run --locked --offline python "$study/translation_check.py" .local --review "$work/fresh.json"
```

Omit `--terms` for the plain run. Use `--socket PATH` for an already running local llama.cpp socket. The archive checks apply to this specific sample only. Keep new inputs and outputs separate. Sensitive files and downloaded texts stay outside Git.

For the CPU run, expand the verified Argos archives into `translate-zh_en-1_9` and `translate-fr_en-1_9` under the working directory. Supply `--argos "$work"` in place of `--vulkan "$work" --terms`. Use Python 3.12 with the two versions above, NumPy 2.5.5, PyYAML 6.0.5 and setuptools 84.2.1 in a separate environment. The runner uses one CPU thread and a four-candidate beam. GPU requests use the model’s chat template, a single user message, temperature zero, seed 17 and repeat penalty 1.05. The actual prompts are in [the runner](translate.py). A separate synthetic example exposed that a fixed one-year entry missed the inclusive boundary for eleven years. The glossary now substitutes the full Arabic numeral before 年以上. This leaves the original prompts unchanged. The runner prints a review warning if the expected inclusive wording is missing and retains the draft. It does not cover every Chinese numeral or paraphrase. Review each term in context.
