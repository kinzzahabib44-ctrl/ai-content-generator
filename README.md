# ✨ AI Content Generator

A professional, production-grade **AI Content Generator** built with **Streamlit + LangChain**, showcasing advanced prompt-engineering techniques across four LLM providers: **OpenAI GPT-4, Anthropic Claude 3, Google Gemini Pro, and Groq Llama 3**.

---

## 🚀 Features

### Content Generation
- 8 content types: Blog Post, Instagram Caption, Facebook Ad, LinkedIn Post, Product Description, Email Newsletter, YouTube Script, Tweet
- Multi-LLM support with live API-key status indicators
- Adjustable temperature, max tokens, word limit, CTA/hashtag/emoji toggles
- Structured JSON output (title, body, hashtags, cta, word_count) via Pydantic

### Prompt Engineering Showcase
- **Role-based prompting** — e.g. "You are a Senior SEO Content Strategist"
- **Chain-of-thought reasoning** — numbered internal reasoning steps per content type
- **Few-shot examples** — one worked example embedded per content type
- **Explicit constraints** — word limits, tone, language, structure
- View the exact engineered prompt before generating

### Evaluation & Optimization
- Heuristic **quality scoring** (0–10): readability + engagement + clarity
- **Hallucination flagging** for unverifiable claims / absolute superlatives
- **A/B Testing** — run two prompt variants and compare scores head-to-head
- **Model Comparison** — generate the same brief across all 4 models at once
- **Evaluation Dashboard** — charts for score trends, per-model averages, content-type mix

### Library & Export
- 80-prompt **Prompt Library** (10 versioned prompts × 8 content types), filterable by tone/industry
- Export generated content as **JSON / TXT / Markdown**

---

## 🗂️ Project Structure

```
ai_content_generator/
├── app.py                  # Main Streamlit application (UI)
├── content_generator.py    # ContentGenerator orchestrator class
├── prompt_templates.py     # Role/CoT/few-shot prompt construction
├── prompt_optimizer.py     # Quality scoring, A/B testing, hallucination checks
├── llm_manager.py          # 4-provider LLM integration + cost/retry logic
├── utils.py                # Formatting, export, metrics helper functions
├── prompts_library.json    # 80 pre-built versioned prompt templates
├── .env                    # API key configuration (fill in your keys)
├── requirements.txt        # Python dependencies
└── README.md
```

---

## 🛠️ Installation

1. **Clone / unzip the project**, then create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API keys** — open `.env` and fill in whichever providers you plan to use:
   ```env
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-ant-...
   GOOGLE_API_KEY=...
   GROQ_API_KEY=gsk-...
   ```
   You don't need all four — the app auto-detects which are configured and shows a green/red status dot per model in the sidebar. Models without a valid key are disabled with a clear error if selected.

4. **Run the app:**
   ```bash
   streamlit run app.py
   ```
   The app opens at `http://localhost:8501`.

---

## 📖 Usage Guide

1. **Generate tab** — fill in the content brief (business name, industry, audience, tone, goal), pick a model, optionally preview the engineered prompt, then click **Generate Content**.
2. **A/B Testing tab** — configure two variants (different tone/model/etc.) and run both; the app scores each and declares a winner.
3. **Model Comparison tab** — select multiple models and generate the same brief across all of them side-by-side, with a comparison table.
4. **Prompt Library tab** — browse 80 pre-built prompts, filter by content type / tone / industry, and load one into the generator.
5. **Evaluation Dashboard tab** — view charts of quality-score trends, per-model averages, and content-type distribution across your session.

---

## 🧠 Prompt Engineering Principles Demonstrated

| Principle | Where it's applied |
|---|---|
| **Role-based prompting** | Every prompt opens with a specific expert persona (e.g. "Senior E-commerce Copywriter") tied to the content type. |
| **Constraint specification** | Word limits, tone, language, CTA/hashtag/emoji toggles are explicitly stated in the prompt. |
| **Few-shot learning** | Each content type embeds one compact worked example to anchor style and structure. |
| **Chain-of-thought** | A numbered internal reasoning sequence guides the model through audience analysis → structure → CTA before writing. |
| **Structured output** | The model is instructed to return strict JSON, parsed into a Pydantic schema for reliable downstream use. |
| **Iterative optimization** | A/B testing and the evaluation dashboard let you compare prompt/model variants and converge on the best-performing combination. |

**In interview terms:** *"My project demonstrates advanced prompt engineering principles including role-based prompting, chain of thought, few-shot learning, and structured output formatting. I implemented prompt optimization through A/B testing and iterative refinement. The multi-LLM support allows comparison of outputs across models to ensure consistent quality."*

---

## ⚠️ Error Handling

- **Missing API key** → model is disabled in the UI with a clear inline error before any call is attempted.
- **Rate limiting / transient failures** → automatic retry with exponential backoff (up to 3 attempts).
- **Invalid/malformed model output** → JSON extraction falls back gracefully to raw text rather than crashing.
- **Unavailable model in a multi-model run** → skipped with a status message; the rest of the batch still completes.

---

## 📦 Dependencies

See `requirements.txt` — core stack is `streamlit`, `langchain` (+ per-provider integration packages), `pydantic`, `pandas`, and `plotly`.

---

## 🖼️ Screenshots

<<<<<<< HEAD
![alt text](<Opera Snapshot_2026-07-15_224706_localhost.png>)
![alt text](<Opera Snapshot_2026-07-15_224718_localhost.png>)
=======
<img width="1839" height="881" alt="image" src="https://github.com/user-attachments/assets/1a2806f8-48f4-446c-85d3-82a5f6714605" />
<img width="1839" height="881" alt="image" src="https://github.com/user-attachments/assets/8ddf9bd7-96e4-4d49-ab50-014c85c5c452" />
<img width="1839" height="881" alt="image" src="https://github.com/user-attachments/assets/8ef085e3-3487-47ee-b314-dd2150c1b8d7" />

>>>>>>> 146ee0cc7a3521ab2ab77e5fb5b88ce5e540a1cc
---

## 📄 License

MIT — free to use, modify, and extend for personal or commercial projects.
