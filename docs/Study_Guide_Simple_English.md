# FixIT AI — Simple-English study and demo guide

This guide uses small words on purpose. It is for learning and for explaining the project to your professor. It does not hide what is unfinished.

## The project in one sentence

FixIT AI is a small help-desk assistant demo: it reads a problem, puts it in a team bucket, flags dangerous problems for a person, looks up a tiny set of help notes, and can ask a language model to use local support tools.

Think of a school office. A student gives a note saying “the Wi-Fi is broken.” FixIT puts that note in the network tray. If the note says “ransomware,” FixIT raises its hand and asks a human for help. If someone asks a question, FixIT looks in the instruction book and points to the page it used. It should not pretend that every answer is certain.

## Important honesty: what this version really does

- The default demo is **simulated**. It uses simple word rules and a deterministic pretend agent. It is not an AI model.
- Real Groq calls were run for text classification, RAG answer generation, and three Workshop 5 agent settings. The saved JSON files under `resultats/` contain those runs. Audio and image calls were not benchmarked.
- The question route now uses the local MiniLM embedding model to find procedure passages. It checks a measured refusal threshold before any Groq answer call. Simulated answers quote the retrieved passage.
- Workshop 5 is implemented: `/agent` has five JSON Schema tools, a real Groq tool-calling loop, argument checks, a five-turn limit, and a code guard against unrequested tickets. The local simulated mode is still a predictable rule based demo.
- The CSV data and generated error pictures are examples made for the project, not real company records.
- `python -m evaluation.mesurer_tout --simule` reports the local rule demo. Never call that a Groq score.
- Workshop 5 real results are mixed: Qwen chose the expected tools on 19/20 tasks. The original annotation score was 7/20 complete tasks; after documented rescoring it is 17/20. A correct tool choice does not guarantee a good explanation afterward.

## RAG: search first, answer second

RAG means **search first, answer second**. Imagine asking a teacher something. The teacher opens the class book, finds the page, then shows you where the answer came from. FixIT does that with Solenis procedure notes.

1. `data/procedures/*.md` are the instruction books.
2. `app/decoupage.py` breaks the books into small titled pieces.
3. `app/embeddings.py` turns each piece and the question into lists of numbers called vectors. MiniLM is a local language model used to compare meaning.
4. `app/recherche.py` compares the question vector with every passage vector and returns the closest pieces.
5. `app/rag.py` checks the closest score against a refusal threshold. Too low means “Information insufficient” **before any Groq answer request**.
6. In simulated mode the API returns the found passage text. In real mode Groq receives only the question and the found passages. The code checks that cited IDs were actually provided.

There are 37 procedure passages. To see search measurements, run `python -m evaluation.evaluer_rag --modele minilm` or `--modele mpnet`. Each uses a separate 18-question calibration set, then evaluates the same 44 unique questions (36 answerable, 8 out of scope). MiniLM selects threshold 0.35; on test it has zero false refusals and refuses 7/8 out-of-scope questions. One unknown question, Q38 about telework, slips through and matches an unrelated network passage. MiniLM retrieval scores: Recall@1 0.528 (19/36), Recall@3 0.806 (29/36), Recall@5 0.944 (34/36), MRR 0.689. MPNet selects threshold 0.40; it also has zero false refusals and refuses 7/8 unknown questions, with Q42 slipping through. MPNet Recall@1 0.556 (20/36), Recall@3 0.806 (29/36), Recall@5 0.833 (30/36), MRR 0.668. Per the assignment's rule, a gap under five questions is not enough to call one embedding better. These values measure local passage search, not Groq answer writing. Detailed records are `resultats/rag_minilm.json` and `resultats/rag_mpnet.json`.

For a ready-made RAG demo, run `python -m evaluation.demo_rag`. It shows the warranty answer with P14, a correct car-repair refusal, and the known telework false accept Q38. You can also demonstrate the first two in `/docs`. Do not use the telework question as the refusal demo: MiniLM currently gives it an irrelevant network answer. Showing that failure is useful for the error-analysis part of the defense.

To compare the other embedding model, run `python -m evaluation.evaluer_rag --modele mpnet`. MPNet is larger and took several minutes to download on the first run here. To measure generated answer quality, run `python -m evaluation.evaluer_reponses_rag --reel --modele qwen/qwen3.8-27b` only after putting a valid `GROQ_API_KEY` in `.env`. It compares the same questions with and without retrieved documents and saves results. This real run may take several minutes. Never use `--reel` without a real key.

## Start the project on Windows

Open PowerShell. Type each line, press Enter, and wait for it to finish:

```powershell
cd "C:\Users\nadin\Documents\ChatGPT\ML"
python -m pip install -r requirements.txt
python tests/tout.py
```

The test command should end with **`32/32 tests réussis`** (or a newer count if tests have been added). The tests include expected rejections. A test can pass by proving that bad input is refused correctly.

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
| 2 | API, Pydantic contract, simulated/real modes, secret in `.env` | A clear front door, checked forms, and a secret kept private | API and schemas exist; real Groq text, RAG, and agent runs are saved in `resultats/` |
| 2 | Constrained output and a business rule | Allowed labels and a code rule that can overrule a guess | Categories and R-CRITIQUE work |
| 1 | “I do not know” / human review justified by a measured threshold | Refuse uncertain cases using evidence | RAG thresholds are measured; each has one false acceptance on the held-out unknown questions, which must be discussed |
| 4 | Agent, at least 3 JSON Schema tools, max turns, no unasked action | Model asks for tools; code checks each action | Five tools, a 5-turn loop, ticket guard, tests, and three agent configurations exist; the real answer score still needs improvement |
| 3 | At least 20 labelled examples plus a metric | Try the system on known examples and count results | 72 synthetic tickets and hand-written metrics exist; a real Qwen run is saved |
| 2 | Controlled comparison, change one thing, count examples of difference | Fairly compare two versions | Agent model and tool-description comparisons are measured; a full three-model classification comparison is still missing |

The brief also asks for a demo (successful case, refused/review case, handled error) and gives bonus marks for media, RAG, error diagnosis, and latency. Those are additional expectations, not part of the 14-point sum above.

## Was an AI agent in Workshop 5?

**Yes.** The project brief itself maps “the agent and its tools” to Workshop 5. The key idea is: the model can suggest a tool and arguments, but the Python program checks and runs that tool. The program must not let the model secretly create a ticket or loop forever.

In Workshop 5, explain it like this:

1. A tool is an ordinary Python function, such as looking up `PC1001`.
2. A JSON Schema is a small form describing the tool's inputs.
3. `tool_call_id` connects the model's request to the tool's result.
4. `max_tours=5` stops the conversation from looping forever.
5. The program, not the model, enforces safety rules.
6. `app/agent.py` keeps a conversation: user asks, model requests a tool, Python runs it, its result is sent back with the matching `tool_call_id`, then the model writes the final answer.
7. `app/outils.py` has five tools: read a computer record, check warranty, calculate SLA, search a procedure, and create a ticket.
8. `evaluation/evaluer_agent.py` runs 20 tasks and checks chosen tools and required answer facts. Run `python -m evaluation.evaluer_agent --reel --configuration qwen_precis` to repeat the real Qwen run.

The real Qwen precise-schema result is **19/20 correct tool sequences and 17/20 fully correct tasks after documented rescoring (the original score was 7/20)**. The GPT-OSS precise-schema result is 18/20 tools and 13/20 full tasks after documented rescoring (original 3/20). Their full-task difference is 4, below the project's 5-example rule; GPT-OSS was faster in this run (median 13.3 seconds vs 18.2 seconds). Report that trade-off and do not claim a reliable winner. Both had zero unrequested tickets and zero failures on A14/A16/A17. The Qwen vague-schema run gets 17/20 after rescoring (original score 6/20), has one additional tool call tolerated for A08, and reached the 5-turn cap once. Original traces are in `resultats/agent_*_reel.json`; rescored copies end in `_rescore.json`.

One honest weakness: the evaluator checks required words in the final answer. This is a simple school metric, so a paraphrase may be marked wrong even if a person would accept it. It also found many cases where the tool was right but the written answer missed a required fact. The next improvement is to make the agent summarize tool results with a short checked template, then measure again.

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
| `app/agent.py` | The Workshop 5 brain: it asks the model for tools, checks each request, runs it, and sends the result back. |
| `app/embeddings.py`, `app/recherche.py`, `app/decoupage.py`, `app/rag.py` | Turn procedures into vectors, find close passages, apply the refusal threshold, and return a cited passage. |
| `evaluation/metriques.py` | The scorekeeper. It counts correct and incorrect answers by hand. |
| `data/tickets.csv` | Practice notes with the expected team written beside each one. |
| `data/procedures/` | The pretend company's instruction notes. |
| `resultats/` | Saved output from the simulated score run. |
| `tests/` | Small checks that tell us if important behavior still works. |

## 57 likely professor questions, with very simple answers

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
17. **What does “information insufficient” mean?** No procedure was close enough, so the system refused.
18. **What does RAG do?** It finds a useful procedure before answering.
19. **Why return a source ID?** It shows exactly which passage supported the answer.
20. **What is the threshold?** A cutoff score; below it the system refuses before an answer-model request.
21. **How was the threshold chosen?** From separate labelled calibration questions, aiming for no false refusals and as many correct refusals as possible.
22. **Did it work perfectly on evaluation?** No. Both models refused no answerable test questions and correctly refused seven unknown ones, but each let one unknown question through.
23. **What is Recall@3?** The share of answerable questions whose expected passage appears in the first three results.
24. **What is MRR?** A score that rewards the expected passage for appearing near the top.
25. **What happens below threshold?** “Information insufficient”; the Groq answer method is not called.
26. **What is an agent supposed to do?** Choose a permitted tool; the program checks before running it.
27. **What is still missing?** A complete voice dataset and benchmark, image benchmark, all planned controlled model comparisons, and improvement of the agent's final-answer quality.
28. **What is a passage?** One small piece of a procedure.
29. **Why split documents into pieces?** It is easier to find one helpful paragraph than search a whole book.
30. **What is an embedding?** A list of numbers that represents what a sentence means.
31. **Why use MiniLM?** It is a small multilingual model that can run locally for search.
32. **Does MiniLM write the answer?** No. It finds matching passages.
33. **What is cosine similarity?** A score for how similarly two meaning-vectors point.
34. **Why make vectors length one?** Then their dot product acts like a cosine score.
35. **Why use the same embedding model for documents and questions?** Their vectors must have the same size and meaning system.
36. **What does top-k mean?** Keep the best k matches; this answer route requests three.
37. **Why is `[::-1]` used after `argsort`?** `argsort` gives smallest scores first; reversing puts the biggest first.
38. **What is Recall@1?** How often the expected passage is the first result.
39. **What is Recall@3?** How often it appears in the first three results.
40. **What is Recall@5?** How often it appears in the first five results.
41. **What is MRR?** A score that rewards the right passage for appearing near the top.
42. **Why measure search alone?** To separate a search mistake from a writing mistake.
43. **How many answerable questions are tested?** Thirty-six.
44. **How many questions are outside the procedure set?** Eight.
45. **What is calibration?** A separate practice set used to choose a cutoff.
46. **Why not pick the threshold using test questions?** Then the test teaches us the answer and is no longer fair.
47. **What threshold did this run choose?** 0.35 for MiniLM and 0.40 for MPNet, from separate calibration questions.
48. **Why round the score?** To make a tiny computer-number difference at the boundary behave consistently.
49. **Did the threshold make zero mistakes on evaluation?** No. Each model let one unknown question through, even though it refused the other seven.
50. **Why report false refusals?** We should not hide when the system fails to answer something it could answer.
51. **Does high Recall@3 prove the whole answer is correct?** No. It only checks whether search found the expected passage.
52. **What still needs measuring about generated answers?** Correct facts, mistaken refusals, correct refusals, invalid sources, and time.
53. **What does the source ID do?** It points to the exact passage used.
54. **Can the model invent a source ID?** The program removes citations that were not among the supplied passages.
55. **What happens below threshold?** FixIT refuses before calling Groq to write an answer.
56. **What does real mode add?** Groq writes an answer using only the retrieved passages.
57. **What does simulated mode add?** It lets us show search without a network call by returning the passage itself.

## The workshop story, from the front door to the helper

Imagine the IT desk as a little office with five rooms:

1. **Workshop 1 — the front desk.** `app/main.py` gives the project web doors like `/incident`; `app/schemas.py` checks the forms. Run the server with `python -m uvicorn app.main:app --reload`, then use `http://127.0.0.1:8000/docs`.
2. **Workshop 2 — the sorting desk.** `app/classifieur.py` assigns one of four support teams. `evaluation/metriques.py` counts correct and mistaken labels. A real Qwen run on 72 tickets scored 69/72 correct (accuracy 0.958) and macro-F1 0.956. This is one model run, not a comparison of all three models from the brief.
3. **Workshop 3 — the noisy mail room.** `app/validation_fichiers.py` checks real file bytes and size before accepting audio or images. `app/fournisseurs.py` has Groq/Whisper and vision call code, but there are no audio recordings or full audio/image benchmark runs in this project. The image folder has generated examples; it still needs a scored image evaluation. So explain this as a partial workshop, not a finished multimodal benchmark.
4. **Workshop 4 — the library.** `app/decoupage.py` makes passages from the procedure books; `app/embeddings.py` and `app/recherche.py` find likely pages; `app/rag.py` refuses when the match is too weak, then asks Groq to answer from passages and checks citations. Search-only Recall@3 is 29/36 for both MiniLM and MPNet. On the real answer comparison, RAG covered all expected facts on 22/36 answerable questions after documented rescoring (original 14/36); without RAG it covered 3/36 (original 0/36). RAG also had 8 false refusals versus 19 without RAG, and all 8 out-of-scope questions were refused with RAG. This shows a measured improvement, but 22/36 still means the answer quality needs work. See `resultats/reponses_rag_reelles_rescore.json` and the method in `docs/Rescoring.md`.
5. **Workshop 5 — the assistant with hands.** `app/agent.py` offers five tools described by JSON Schema. The model chooses; Python validates arguments and decides whether to run them. `tool_call_id` matches a tool answer to the request, and `max_tours=5` prevents endless looping. `creer_ticket` has a separate code guard: no explicit request, no new ticket. Qwen had 17/20 fully correct tasks after documented rescoring (original 7/20) and GPT-OSS 13/20 (original 3/20); the four-task gap is below the five-example rule. GPT-OSS was faster in this run. Neither run created an unrequested ticket. The details are in `resultats/agent_*_reel.json`.

## What is still missing before the original brief is fully complete?

- Workshop 3 needs audio files, transcription cache, end-to-end WER/classification measurements, and an image evaluator.
- Workshop 2 needs the planned model-to-model and few-shot comparisons. Only one real text classification run is saved.
- Workshop 5 has real Qwen and GPT-OSS runs on the same task set, plus the precise/vague schema comparison. The final response checker is simple word matching and misses valid paraphrases; improving that measurement and the model's summaries would help.
- The latency bonus asks for 20 repeated calls and min/median/max; the current agent evaluator reports task median, not that separate 20-repeat classifier benchmark.
- The long report and demo guide should be treated as study notes; they do not yet provide every requested line-by-line code explanation and every appendix in the original brief.

The honest presentation line is: “The core route, measured RAG, and Workshop 5 tool loop are implemented. I can show their tests and real saved runs. The media benchmarks and some planned comparisons remain incomplete, and the agent's final answers are the clearest weakness.”
