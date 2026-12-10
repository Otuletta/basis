# basis

*[Versión en español](README.md) · [Video (in Spanish)](https://youtu.be/b943oNOoVTk)*

basis reviews scientific papers. It reads the paper together with its data, its code and its supplements, extracts its main claims and checks each one against the evidence in the folder. When there are data, it redoes the calculations. In the end it writes a report for each paper, which we call a *dossier*, with a recommendation: accept, minor revision, major revision or reject.

Everything basis says comes with the exact sentence from the paper or file that supports it, along with its page. A separate command then checks all of those quotes again without calling any AI model.

One rule has guided the design: accusing authors of an error that does not exist is worse than saying "this cannot be known". So before a suspicion reaches the dossier, basis asks a model, in a separate request, to defend the authors. Whatever does not survive that defense is withdrawn, and whatever remains in doubt becomes a question for the authors, not an accusation.

## What you need

- **A computer with macOS or Windows** and an internet connection. basis has been tested on both.
- **An API key** from Anthropic, OpenAI or Google (Gemini), with credit. Reviewing a paper costs about $0.50. How to get one is explained below.
- **If you have no key**, you can replay our review of the five competition folders for free (see [Replay our review without a key](#replay-our-review-without-a-key)) or use a model that runs on your own computer (see [No key: a model on your computer](#no-key-a-model-on-your-computer)).

You do not need Python installed: steps 2 and 5 install everything.

## Installation (once)

### 1. Open a terminal

The terminal is a window where you type commands. You type (or paste) each command and run it by pressing Enter.

- **macOS:** press Cmd + Space, type `Terminal` and press Enter.
- **Windows:** open the Start menu, type `PowerShell` and press Enter.

### 2. Install uv

[uv](https://docs.astral.sh/uv/) is the tool that downloads Python and everything basis needs. Paste the command for your system into the terminal and press Enter.

On macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

When it finishes, **close the terminal and open a new one**; otherwise the terminal will not find uv yet. To check that it is installed, type `uv --version`: a version number should appear.

### 3. Download basis

On this repository's GitHub page, click the green **Code** button and then **Download ZIP**. Unzip the file wherever you like, for example in your Documents folder. You will get a folder called `basis-main`. On Windows there may be one `basis-main` folder inside another: use the inner one, the one that holds `pyproject.toml`.

If you use Git, you can clone it instead:

```bash
git clone https://github.com/Otuletta/basis.git
```

### 4. Go into the basis folder from the terminal

Type `cd` followed by a space, drag the basis folder from your file explorer onto the terminal window (this types its path for you) and press Enter.

### 5. Install basis

```bash
uv sync
```

The first time takes a few minutes, because it downloads Python 3.12 and the libraries basis uses. The versions are exactly those in the `uv.lock` file, the same ones our tests used.

## Get an API key

One of these three is enough. Each provider charges by use, so you need an account with credit.

| Provider | Where to create the key | Variable name |
|---|---|---|
| Anthropic | [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys) | `ANTHROPIC_API_KEY` |
| OpenAI | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | `OPENAI_API_KEY` |
| Google | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | `GEMINI_API_KEY` |

Two warnings:

- **Gemini needs a key with billing enabled.** The free tier does not include the most capable model basis uses, and its daily limits are not enough to review a paper.
- **With OpenAI, new accounts or accounts with little spending so far** have a lower per-minute limit. basis waits and retries on its own, but the review takes longer.

You do not need to configure anything yet: the easiest way to give basis your key is to paste it into the page, as explained next.

## Review papers in the browser

This is the simplest way to use basis.

1. In the terminal, inside the basis folder, type:

   ```bash
   uv run basis open
   ```

   basis will open in your browser. If it does not, copy the address shown in the terminal (usually `http://127.0.0.1:8765`) into your browser.

2. **Add your key.** Click **APIs** at the top right. Choose your provider, paste the key and click **Check and use**. If you leave the box "Remember it on this computer" ticked, basis saves the key in a file called `.env` inside its folder, and you will not have to enter it again. The key never leaves your computer except to go to its provider.

3. **Add the papers.** Drag onto the page the folder of one paper, several folders, or a folder that contains several; you can also click **Choose PDFs**. Ideally each paper has its own folder with its data, its code and its supplements, like the competition folders: the more evidence basis has, the more it can check.

4. basis shows how much the review will cost and how long it will take. Click **Review**. You will see the review as it is written; one paper takes about a minute.

5. When it finishes, click **Open the review**. Each underlined phrase opens its details and the quote that supports it in the margin.

Reviews are saved in the `revisiones` folder, inside the basis folder. To see an earlier review again, click **Open a review** on the home page.

To close basis, go back to the terminal and press Ctrl + C.

## Review from the terminal

If you prefer not to use the browser, basis also works from the terminal alone. In that case, you give it the key in the `.env` file:

1. Make a copy of the `.env.example` file and name it `.env` (on macOS: `cp .env.example .env`; on Windows: `copy .env.example .env`).
2. Open `.env` in a text editor (on macOS: `open -e .env`; on Windows: `notepad .env`) and paste your key right after the `=` sign on its line, with no spaces. For example: `ANTHROPIC_API_KEY=sk-ant-...`
3. Save the file.

If you already saved the key from the page, this step is done.

Then, to review a folder:

```bash
uv run basis review path/to/the/folder
```

Instead of typing the path, you can drag the folder onto the terminal. It accepts a single PDF, one paper's folder or a folder that contains several.

When it finishes, `revisiones/` will hold:

- one folder per paper, with its `dossier.md` (the report, readable in any text editor) and its `dossier.json` (the same data for a program);
- `coleccion.md` and `coleccion.json`, with a summary of all the papers together;
- `ejecucion.json`, with every call to a model: which model, what it cost and how long it took;
- `respuestas.json`, the recording of every model reply, which lets you repeat the identical review;
- `entrada/`, a copy of the PDFs so the browser can show their pages.

Some useful options:

- `--language en` writes the review in English (`es` for Spanish). By default, the system language is used.
- `--provider openai` chooses the provider if you have several keys. Without it, basis uses the one you chose in the page or, if you chose none, the first with a key in this order: Anthropic, OpenAI and Google. Its values are `anthropic`, `openai`, `gemini` and `local`.
- `-o another/folder` saves the review in another folder instead of `revisiones/`.

To see every option: `uv run basis review --help`.

To check afterwards that every quote in a review appears word for word in its file and on the stated page, and that the files have not changed since:

```bash
uv run basis audit path/to/the/folder -o revisiones
```

This check calls no model and costs nothing.

## Replay our review without a key

The `ejemplo` folder holds the recording of our review of the five competition folders (`AI_Robotix_Hackathon_Papers`). With it, basis redoes that whole review without calling any model: it needs no key and costs nothing. The dossiers of that review can also be read directly on GitHub, for example `ejemplo/02_Cohen_2018_CancerSEEK/dossier.md`, and `ejemplo/ejecucion.json` lists the 79 calls with their model, cost and time.

```bash
uv run basis review path/to/AI_Robotix_Hackathon_Papers --replay ejemplo -o revisiones/ejemplo
```

It takes a few seconds (up to a minute on a slow computer), plus the download the first time (see below). The models' replies come from the recording, but everything else really runs again: the search for each quote in its files, the code of the recalculations, the statistical checks, applying the authors' defense and the final recommendation. The result is the same dossiers we got.

Two things worth knowing:

- **It needs internet the first time.** The original review used files that the papers cite, such as the CancerSEEK code repository, and basis downloads them again (about 140 MB) and checks that they are identical byte for byte. After that they are kept in `~/.cache/basis/descargas`.
- **The dossiers are in English,** because that review was made in English. A replay always keeps the language of its recording.

To see it in the browser, type `uv run basis open` and click **Open a review**. To check its quotes:

```bash
uv run basis audit path/to/AI_Robotix_Hackathon_Papers -o revisiones/ejemplo
```

## How to read a review

**The recommendation** is one of four: accept, minor revision, major revision or reject. It comes with a confidence (high, medium or low) and an explanation of what decides it.

**Each claim** of the paper gets one of three verdicts:

- **Verified:** the evidence in the folder supports it.
- **Contradicted:** there is evidence in the folder against it, and that evidence has survived the defense.
- **Cannot be assessed:** the folder does not hold what is needed to tell. This is not a judgment against the paper.

The confidence of each verdict depends on the kind of evidence: it is higher when basis redid the calculation with the data, and lower when it could only read the text. It never depends on how sure the model says it is.

**Findings** are the concrete problems. Those the defense confirmed appear as problems; those it left in doubt appear as unconfirmed doubts and lead to questions for the authors. Suspicions the defense took apart do not simply disappear: they are listed separately as withdrawn suspicions, with the reason. Missing information does not go through the defense, because it accuses no one of an error.

**Data and code** shows every calculation basis redid with the folder's data, the code it used, the paper's figure and the one it got.

## How it works

1. **Reading.** basis reads PDF as well as Word, LaTeX, HTML, Markdown and text; tables in CSV, Excel, OpenDocument, SPSS, Stata and R; code and compressed archives. It tells the paper apart from its supplements and from published corrections. It also downloads what the paper itself cites and is public (GitHub repositories, Zenodo, Figshare, OSF, Dataverse, GEO, or the paper's supplements in Europe PMC), within size and time limits. It never looks for other people's opinions of the paper.
2. **Map.** A model reads the whole folder and extracts between three and seven claims, central ones first, each with its literal sentence. It also describes the study design, writes a summary of fewer than 150 words and notes what the paper does not report.
3. **Checking each claim.** For each claim, a model looks for the evidence for and against. Every quote it returns is searched for in the files. If it appears word for word, or almost (with its numbers and negations intact, and then labeled as a near-verbatim quote), basis keeps the file's own words; otherwise it is dropped. A "contradicted" verdict without a checked quote that contradicts the claim becomes "cannot be assessed".
4. **Numbers.** Whatever can be checked without a model is checked without one: confidence intervals that are off-center, P values that do not fit their interval, percentages that do not follow from their counts. If the folder has data, a model writes code to recalculate specific figures of the paper, and basis runs it in an isolated environment and compares the result with the published figure, allowing for rounding.
5. **Defense.** Every suspicion that accuses the authors goes to a separate request with the opposite instruction: find the benign explanation (units, rounding, subgroups, an erratum already corrected). If the suspicion falls, it is withdrawn; if it remains in doubt, it becomes a question; if it holds only in part, only that part is kept. The most capable model handles it, except for minor issues within a claim, which go to the mid model.
6. **Recommendation.** A model writes it from all of the above, within fixed rules: rejection is never recommended without a confirmed major problem in a central claim, and such a problem rules out recommending only a minor revision.
7. **Collection.** When several papers are reviewed together, basis also writes a joint summary: tensions between papers, data or resources they share, and what further evidence would be needed.

Papers are reviewed in parallel, and each stage starts as soon as it has what it needs.

## Models, time and cost

basis uses three models from each provider: a fast one for small tasks, a mid one for most of the work and a top one for most of the defense.

| Provider | Fast | Mid | Top |
|---|---|---|---|
| Anthropic | Claude Haiku 5.5 | Claude Sonnet 5.5 | Claude Opus 5.5 |
| OpenAI | GPT-6 Luna | GPT-6.2 Sol | GPT-6.2 Astra |
| Google | Gemini 3.5 Flash-Lite | Gemini 4 Hydrogen | Gemini 4 Carbon |

The exact model IDs are `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5`; `gpt-6-luna`, `gpt-6.2-sol` and `gpt-6.2-astra`; and `gemini-3.5-flash-lite`, `gemini-4-hydrogen` and `gemini-4-carbon`. The reasoning effort is low for the fast and mid models and medium for the top one.

Our review of the five competition folders with Anthropic, starting from scratch (no saved replies from earlier runs):

| | Time | Cost |
|---|---|---|
| The five folders | 1 min 31 s | $2.66 |
| Each paper | 33 to 54 s | $0.38 to $0.84 |

The time for each paper counts from when basis starts asking the model. Before that comes a part done on your own computer (reading the PDFs and tables, and downloading and checking what the paper cites), and that part depends on how fast the computer is: on our Mac it took about 34 s for the five folders at once. On a much slower Windows PC, reviewing Cohen et al. (2018) alone took 1 min 35 s: 67 s preparing its files and 28 s with the model. It cost $0.40 and came out as minor revision, the same as on the Mac.

The most expensive paper is Mathys et al. (2019), because its folder is the largest, with about 137,000 characters of text. That same day, other full reviews starting from scratch, with this version or very similar ones, cost between $2.28 and $2.87. Before starting, basis estimates the cost and time of each folder from its size, and adjusts the estimate with your own reviews. It is a guide, not a cap: what makes a review expensive is how many suspicions reach the defense, and that cannot be known in advance. In one test with Gemini, a paper estimated at $0.30 cost $0.77.

The same five folders with each provider, also starting from scratch, with a version of basis from a few hours earlier:

| Provider | Time | Cost |
|---|---|---|
| Anthropic | 1 min 27 s | $2.28 |
| OpenAI | 2 min 05 s | $2.01 |
| Google | 1 min 42 s | $2.36 |

All three finished without errors. OpenAI was harsher: it recommended major revision for three of the five papers. Gemini was more lenient and sent fewer suspicions to the defense.

## No key: a model on your computer

If you have [Ollama](https://ollama.com) installed, basis can use one of its models with no key and no cost. Download the model first with `ollama pull qwen3:14b`, and then:

```bash
uv run basis review path/to/the/folder --local qwen3:14b
```

In the page, the same model is chosen under **APIs**, **Local** tab. It is much slower and less reliable than the paid models. On a test paper with six errors planted on purpose, qwen3:14b found five without a single false accusation, but it took 32 minutes. We recommend models of about 14 billion parameters or more, with a large context. If a paper does not fit in the model's context, basis says so instead of cutting it.

## Security

The code the models write to recalculate figures runs on your computer, so basis isolates it. On macOS, the system itself prevents it from writing to disk, connecting to the internet, launching other programs and reading your personal folders; on top of that, a guard inside Python and resource limits hold it back. On Windows only the guard applies, plus a limit of 90 s per calculation, so there we recommend running basis inside a virtual machine without your personal data or your keys.

## If something goes wrong

- **The terminal says it cannot find `uv`.** Close the terminal, open a new one and try again. If it still cannot find it, repeat step 2.
- **On Windows, `uv sync` fails while installing Python** (for example, with the message "Missing expected target directory for Python minor version link"). This is a known uv bug. Run `uv sync` again. If it still fails and you already have Python 3.12 or 3.13 installed, use `uv sync --python 3.13 --no-python-downloads` (or `3.12`) and add those same two options right after `uv run` in every command, for example `uv run --python 3.13 --no-python-downloads basis open`.
- **basis says it cannot find any API key.** Add it from the page (**APIs** button) or in the `.env` file, as explained above.
- **The browser does not open by itself.** Copy the address shown in the terminal into your browser.
- **A paper shows issues.** The review details them: for example, a file that could not be read or a calculation that could not run. The rest of the review is still valid.
- **The provider rejects the key or says there is no credit left.** Check the key and the balance on the provider's site.

## Known limits and one documented failure

**The recommendation can vary between runs.** When a paper sits on the line between minor and major revision, two runs may not agree. In three full reviews of the five folders, each paper's most frequent recommendation appeared in 12 of the 15 reviews. That is why `--replay` exists: so that a specific review can be reproduced exactly.

**The defense does not see the whole folder.** To keep costs down, the model that defends the authors receives the claim, the suspicion, its quotes and an excerpt of the surrounding text, but not the whole folder. Sometimes it leaves a suspicion in doubt because the answer was in a supplement it did not see. The error goes in the safe direction: the suspicion stays a question, not an accusation.

**A failure we found.** In one of our reviews, basis confirmed as a major problem in Parsons et al. (2008) that Table 3 contradicted the text. It was not true: when the PDF's text was extracted, one row of the table had been flattened and its columns were read out of place. The defense model noticed and explained it, but its overall verdict was to uphold the suspicion, because another part of it was valid, and that part carried the rest along. Since then the defense can uphold a suspicion only in part: basis rewrites the finding with what holds and lowers its severity if what remains is a detail. In the next review, ten of the thirty-five defenses were narrowed this way.

## Credits and license

basis uses, among others, these open-source libraries: pypdfium2 (PDF reading); pandas, NumPy, SciPy, statsmodels and scikit-learn (calculations); python-calamine and openpyxl (Excel); rdata and pyreadstat (R, SPSS and Stata); rapidfuzz (quote search); Pillow (images); pydantic, Typer and Rich; httpx2; and the official Anthropic, OpenAI and Google SDKs. All have permissive licenses (MIT, MIT-CMU, BSD or Apache 2.0) that allow commercial use. The Funnel Sans and STIX Two Text fonts of the browser page are distributed under the SIL Open Font License 1.1.

The papers of the competition collection are not in this repository and must not be redistributed.

basis is released under the MIT license.
