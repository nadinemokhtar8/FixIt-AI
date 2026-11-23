# FixIT AI — Simple-English study and demo guide

This guide uses small words on purpose. It is for learning and for explaining the project to your professor. It does not hide what is unfinished.

## The project in one sentence

FixIT AI is a small help-desk assistant demo: it reads a problem, puts it in a team bucket, flags dangerous problems for a person, looks up a tiny set of help notes, and demonstrates one computer lookup tool.

Think of a school office. A student gives a note saying “the Wi-Fi is broken.” FixIT puts that note in the network tray. If the note says “ransomware,” FixIT raises its hand and asks a human for help. It should not pretend that every answer is certain.

## Important honesty: what this version really does

- The default demo is **simulated**. It uses simple word rules. It is not an AI model.
- There is Groq connection code for text, audio, and image calls. No real model call or real benchmark has been run here.
- The question route is a tiny keyword demo. It is not yet the full embedding-based RAG system described in the assignment.
- The agent route is a simple pattern matcher. It is not yet the Workshop 5 LLM tool-calling loop.
- The CSV data and generated error pictures are examples made for the project, not real company records.
- `python -m evaluation.mesurer_tout --simule` reports the local rule demo. Never call that a Groq score.

## Start the project on Windows

Open PowerShell. Type each line, press Enter, and wait for it to finish:

```powershell
cd "C:\Users\nadin\Documents\ChatGPT\ML"
python -m pip install -r requirements.txt
python tests/tout.py
```

The test command should end with **`12/12 tests réussis`**. The tests include expected rejections. A test can pass by proving that bad input is refused correctly.

Start the web API with:

```powershell
python -m uvicorn app.main:app --reload
```

Keep this window open. Visit **http://127.0.0.1:8000/docs**. This page is a control panel for trying the routes. Stop the server with **Ctrl+C**.

## Professor demo: a good case and cases safely refused

In `/docs`, open each route, click **Try it out**, paste the example, and click **Execute**.

### Good case

For `POST /incident`, paste:

```json
{"texte":"Le Wi-Fi est lent dans le bureau"}
```

Expected: HTTP 200 and category `reseau`. Say: “The local demo sees Wi-Fi and sends this to the network team.”

### Important case sent to a human

For `POST /incident`, paste:

```json
{"texte":"ransomware chiffre les fichiers du service"}
```

Expected: HTTP 200, severity 5, `revue_humaine`, rule `R-CRITIQUE`. Say: “The code rule is in charge here. It does not let an ordinary model answer overrule a critical security warning.”

### Bad input refused

For `POST /incident`, paste:

```json
{"texte":"ok"}
```

Expected: HTTP 422. That is a good safety result: the ticket is too short to be useful.

### Question with no known answer

For `POST /question`, paste:

```json
{"question":"Quelle est la politique de télétravail ?"}
```

Expected: “Information insuffisante.” Explain that the demo refuses this question because it does not match the small set of supported topics.

### Fake image file refused

Use this PowerShell command in a second window to make a tiny fake file named `.png` and send it:

```powershell
Set-Content -Path faux.png -Value 'MZ-this-is-not-a-picture' -NoNewline
curl.exe -X POST "http://127.0.0.1:8000/incident/image" -F "fichier=@faux.png;type=image/png"
Remove-Item faux.png
```

Expected: HTTP 415. The server checks the bytes inside the file. It does not trust the `.png` name.

## Run the tests and explain their result

```powershell
python tests/tout.py
python tests/test_demo_prof.py
```

Say: “These tests check both normal work and safe rejection. For example, the short ticket should return 422, so that negative example is a passing test. It would be bad if the server accepted it as a real incident.”

Do not try to make the whole test suite fail during the presentation. The professor wants to see a failure case handled correctly, not broken code.

## The 14-point core rubric in the pasted project brief

The brief adds up six core items to 14 points. There are separate demonstration and bonus marks too.

| Points | What the teacher wants | Plain meaning | Current state |
|---:|---|---|---|
| 2 | API, Pydantic contract, simulated/real modes, secret in `.env` | A clear front door, checked forms, and a secret kept private | API and schemas exist; some Groq calls are connected; no real call tested |
| 2 | Constrained output and a business rule | Allowed labels and a code rule that can overrule a guess | Categories and R-CRITIQUE work |
| 1 | “I do not know” / human review justified by a measured threshold | Refuse uncertain cases using evidence | Critical review works; measured RAG threshold is missing |
| 4 | Agent, at least 3 JSON Schema tools, max turns, no unasked action | Model asks for tools; code checks each action | **Mostly missing:** current `/agent` is a simple pattern matcher |
| 3 | At least 20 labelled examples plus a metric | Try the system on known examples and count results | 72 synthetic tickets and hand-written metrics exist; full evaluator is missing |
| 2 | Controlled comparison, change one thing, count examples of difference | Fairly compare two versions | **Missing:** no full controlled model comparisons |

The brief also asks for a demo (successful case, refused/review case, handled error) and gives bonus marks for media, RAG, error diagnosis, and latency. Those are additional expectations, not part of the 14-point sum above.

## Was an AI agent in Workshop 5?

**Yes.** The project brief itself maps “the agent and its tools” to Workshop 5. The key idea is: the model can suggest a tool and arguments, but the Python program checks and runs that tool. The program must not let the model secretly create a ticket or loop forever.

In a complete Workshop 5 version, expect to explain:

1. A tool is an ordinary Python function, such as looking up `PC1001`.
2. A JSON Schema is a small form describing the tool's inputs.
3. `tool_call_id` connects the model's request to the tool's result.
4. `max_tours=5` stops the conversation from looping forever.
5. The program, not the model, enforces safety rules.

In this checkout, those are concepts in the brief, but the full loop, schemas, five-tool set, and agent evaluation have **not** been implemented. Do not claim they are complete in this demo.

## Explain the main files like you are five

| File | Little-kid explanation |
|---|---|
| `app/main.py` | The receptionist. It receives web requests and sends each to the right room. |
| `app/schemas.py` | The forms. They check that a request has the right shape and length. |
| `app/classifieur.py` | A word matching game. It spots words like Wi-Fi and guesses a team. |
| `app/regles_metier.py` | The safety teacher. It spots words like ransomware and calls a human. |
| `app/fournisseurs.py` | The switch between the pretend helper and the Groq service. |
| `app/validation_fichiers.py` | The doorman. It checks file size and real file signature. |
| `app/outils.py` | Small local actions, such as looking up a pretend computer. |
| `app/agent.py` | A tiny demo that notices a computer number; it is not yet a full AI agent. |
| `app/embeddings.py`, `app/recherche.py`, `app/decoupage.py` | Building blocks for searching documents; the API does not yet use them for full RAG. |
| `evaluation/metriques.py` | The scorekeeper. It counts correct and incorrect answers by hand. |
| `data/tickets.csv` | Practice notes with the expected team written beside each one. |
| `data/procedures/` | The pretend company's instruction notes. |
| `resultats/` | Saved output from the simulated score run. |
| `tests/` | Small checks that tell us if important behavior still works. |

## 20 likely professor questions, with very simple answers

1. **What problem does FixIT solve?** It helps sort IT problems and point to help notes.
2. **Who is Solenis?** A made-up company used for the school project.
3. **What is an API?** A front door one program uses to ask another program for help.
4. **What is FastAPI doing?** It makes the web routes such as `/incident`.
5. **What is Pydantic?** It checks that the request form is valid.
6. **Why four categories?** The assignment defines four IT teams.
7. **What does `classer` do here?** In simulation, it matches words to a category.
8. **Is simulation the same as AI?** No. It is a predictable local demo.
9. **Why use macro-F1?** It gives each category a fair turn in the score.
10. **What is accuracy?** The share of all examples guessed correctly.
11. **Why can accuracy fool us?** A big class can hide mistakes on small classes.
12. **What does R-CRITIQUE do?** It sends a dangerous security case to a person.
13. **Why human review?** A serious mistake can hurt the company, so a person checks it.
14. **What does HTTP 422 mean here?** The request did not pass the input rules.
15. **What does HTTP 415 mean?** The file content is not a supported kind.
16. **Why check file bytes?** A fake file can lie about its filename.
17. **What does “information insufficient” mean?** The little demo does not know an answer from its supported notes.
18. **What is RAG supposed to do?** Find a relevant procedure first, then answer from it.
19. **What is an agent supposed to do?** Choose a permitted tool; the program checks before running it.
20. **What is still missing?** The full LLM agent, full RAG, measured comparisons, and real media evaluation.

## What is missing before saying the original brief is complete?

1. Full agent tool-calling loop, five JSON Schemas, `tool_call_id`, max-turn test, and safety evaluations.
2. RAG API using the local embedding model, ranked passages, real passage citations, and measured refusal threshold.
3. Full test sets for 20 real-style voice messages and 20 image examples; voice files and transcription cache.
4. Evaluators for the three text models, few-shot comparison, voice, images, RAG answers, agent configurations, and latency.
5. Real Groq run with the student's key, saved result JSON, and honest analysis. No result should be invented.
6. Better source verification and an access-control check before reading another employee's computer record.
7. The complete French report appendices: every source line explained, 40+ glossary entries, 50+ oral questions, full result tables and failure analysis.
8. Additional tests requested by the brief (including every API route, 413, all data consistency checks, and agent safety edge cases).

This is the honest answer if asked: “I have a working educational prototype and a rehearsable safe-failure demo. The full research and evaluation scope is not complete yet.”
