# Methodological Discipline

This document defines what it means in practice to **interpret the expressions of Bernard Lonergan and correlate them with phenomena in the contemporary world in an integrated way**. It governs work across `interpretations/`, `phenomena/`, and `correlations/`, complementing the operational rules in [`AGENTS.md`](../AGENTS.md).

## 1. Integrated Work, Not Parallel Tracks

An integrated workspace avoids two symmetric failures:
- **Detached exegesis:** summarizing Lonergan's vocabulary as a self-enclosed doctrinal system with no test against concrete contemporary reality.
- **Decorated commentary:** analyzing current events through common sense or journalism and bolting Lonerganian labels onto the result after the fact.

Integration requires three disciplined operations working together:
1. Establishing **explanatory control** over Lonergan's terms, relations, and developmental trajectory (`interpretations/`).
2. Establishing **empirical and technical control** over contemporary phenomena on their own terms (`phenomena/`).
3. Conducting **bidirectional correlation** that tests explanatory fit, exposes category mistakes, and surfaces reciprocal questions (`correlations/`).

---

## 2. Descriptive vs. Explanatory Knowledge

In *Insight* (`cwl-03-insight`), Lonergan draws a structural distinction between two modes of knowing:

- **Description** relates things to *us*—to our senses, immediate concerns, and commonsense expectations (experiential conjugates: hot/cold, heavy/light, "this feels biased," "markets are panicking"). Description is indispensable for data gathering and everyday praxis, but it cannot by itself establish invariant structural relations.
- **Explanation** relates things to *one another* through verified intelligibility (pure or explanatory conjugates: mass and acceleration in $F = ma$, schemes of recurrence in emergent probability, or the functional relations linking experience, understanding, judgment, and decision).

### Implicit Definition and Systems of Pure Conjugates
Lonergan's core concepts are not standalone dictionary items; they are **implicitly defined** by their mutual explanatory relations within a heuristic structure.
- *Potency, form, and act* are defined together by their isomorphic correspondence to *experience, understanding, and judgment*.
- *Schemes of recurrence* and *emergent probability* are defined together through conditioned series of events, probabilities of emergence, and probabilities of survival.
- *Basic* and *surplus* circuits in *Macroeconomic Dynamics* are defined strictly by their functional roles in producing consumer goods versus capital goods that accelerate production—not by commonsense labels like "necessities vs. luxuries" or "good vs. bad spending."

**Practice rule:** When interpreting a Lonerganian term in `interpretations/`, never rely on a freestanding paraphrase or commonsense illustration alone. State:
1. The system of terms and relations that implicitly defines it,
2. How it differs from commonsense/descriptive usage of the same word, and
3. The exact primary passages (`<book-id>:L<start>-L<end>`) where Lonergan defines and deploys it.

---

## 3. Developmental Reading Across Works

Lonergan's thought developed substantially over four decades through real differentiations, transpositions (notably from medieval faculty psychology to intentionality analysis and from a primarily cognitional-metaphysical focus to existential value, feelings, and historical meaning), and methodological refinements. Do not flatten passages from different periods into a single static glossary.

### Currently Ingested Anchor Texts Within Lonergan's Broader Trajectory

Track continuity, differentiation, and shifts across the currently ingested anchor texts in [`corpus/CATALOG.md`](../corpus/CATALOG.md):

| Book ID | Work | Core Explanatory Focus | Key Developmental Markers |
|---|---|---|---|
| `cwl-02-verbum` | *Verbum: Word and Idea in Aquinas* | Inner word (*verbum*), *intelligere* and *dicere*, direct and reflective understanding in Aquinas's cognitional psychology. | Historical retrieval grounding Lonergan's turn to interiority, while still expressed largely through Thomistic metaphysical and faculty-psychology categories. |
| `cwl-03-insight` | *Insight: A Study of Human Understanding* | Three-level cognitional structure (experience, understanding, judgment); classical, statistical, genetic, and dialectical heuristic structures; emergent probability; generalized empirical method (GEM); scotosis, the four biases (dramatic, individual, group, general), and the longer cycle of decline. | Full transposition to cognitional theory and critical realism; intellectualist center of gravity (ethical/existential chapters rely primarily on rational self-consciousness rather than a developed theory of feelings and values). |
| `method-in-theology-1973` | *Method in Theology* (1973 2nd ed., pre-CWL 14) | Four-level intentional consciousness (adding responsible deliberation/decision); intentional responses of feeling and the scale of values; realms and stages of meaning (common sense, theory, interiority, transcendence); intellectual, moral, and religious conversion; dialectics and the eight functional specialties. | Explicit differentiation of the fourth level as distinct from judgment of fact; explicit role of feelings as apprehending values; historical-mindedness and collaborative division of labor via functional specialization. |
| `cwl-15-macroeconomic-dynamics` | *Macroeconomic Dynamics: An Essay in Circulation Analysis* | Pure circulation analysis: basic vs. surplus productive circuits, monetary circulation and crossovers, pure cycles vs. trade cycles, and the need for macroeconomic norms grounded in real production and exchange variables. | Concrete exemplar of explanatory conjugates applied to an empirical social science; resists both equilibrium-abstraction divorced from productive phases and bureaucratic command solutions. |

These four anchor texts sit within a much wider developmental arc across the 25-volume *Collected Works* and archival materials (see [`corpus/CATALOG.md`](../corpus/CATALOG.md)). Major uningested milestones include *Grace and Freedom* [CWL 1], *Collection* / *A Second Collection* / *A Third Collection* [CWL 4, 13, 16], *Understanding and Being* [CWL 5], *Topics in Education* [CWL 10], *Phenomenology and Logic* [CWL 18], *For a New Political Economy* [CWL 21], *Early Works on Theological Method* [CWL 22–24], and *Early Papers on History* [CWL 25], alongside Latin theological treatises (CWL 7–9, 11–12, 19), philosophical and theological papers (CWL 6, 17, 20), lectures, Q&A transcripts, interviews, and archival manuscripts.

**Practice rule:** Always situate a concept in its specific work and developmental stage. When drawing across works, note explicitly whether a later text *extends*, *differentiates*, *transposes*, or *corrects* an earlier formulation (for example, how `method-in-theology-1973`'s account of feelings and value reshapes the ethical framework of `cwl-03-insight`, or how `cwl-15-macroeconomic-dynamics` operationalizes pure conjugates in economics). Scope every developmental or gap claim strictly to the local texts actually inspected rather than generalizing silently across Lonergan's entire oeuvre, and flag relevant uningested works as open checkpoints.

---

## 4. Functional Differentiation

In `method-in-theology-1973`, Lonergan introduces **functional specialization** to separate distinct cognitive tasks that otherwise collapse into confusion. This workspace adapts that differentiation as an operational discipline so that **descriptive reporting**, **explanatory analysis**, and **normative/evaluative judgments** stay explicitly distinguished yet integrated:

1. **Research (Textual & Empirical Assembly)**
   - *Task:* Establish what is actually in the data.
   - *In this workspace:* Verify exact editions, line ranges, and textual strata (body vs. authorial notes vs. editorial apparatus) in `corpus/`, and assemble verified primary empirical evidence in `phenomena/`.
2. **Interpretation (Understanding Expression)**
   - *Task:* Determine what an author or technical artifact means in its own context.
   - *In this workspace:* Reconstruct Lonergan's implicit definitions, heuristic structures, and internal arguments in `interpretations/` without prematurely translating them into contemporary controversies.
3. **History (Developmental & Concrete Trajectory)**
   - *Task:* Determine "what is going forward" across time.
   - *In this workspace:* Trace both conceptual development across Lonergan's works and the concrete historical, institutional, and technical evolution of a contemporary phenomenon.
4. **Dialectic (Conflicts, Horizons & Biases)**
   - *Task:* Surface fundamental disagreements, counterpositions, blind spots, and structural distortions.
   - *In this workspace:* Compare rival empirical or theoretical accounts of a phenomenon, identify competing readings of Lonergan, and diagnose where horizons clash or bias distorts inquiry.
5. **Foundations (Explicit Horizon & Evaluative Criteria)**
   - *Task:* Make explicit the normative and epistemic grounds from which evaluations are made.
   - *In this workspace:* State openly when an analysis invokes transcendental precepts (*be attentive, be intelligent, be reasonable, be responsible*), the scale of values, or specific domain standards—rather than smuggling value judgments inside descriptive prose.
6. **Correlation & Communication (Integrated Synthesis)**
   - *Task:* Construct coherent explanatory correlations (`correlations/`) and express them clearly for the relevant technical, scholarly, or practical audience without degrading explanatory precision into slogans.

**Practice rule:** Structure documents so a reader can always tell which functional mode is operating in a given section—separating *textual/empirical reporting* from *explanatory modeling*, *dialectical critique*, and *normative judgment*.

---

## 5. Correlation Discipline: Bidirectional Accountability

Correlation is **not** one-way application of Lonergan as a master key to contemporary life. Every study in `correlations/` must rest on grounded work in `interpretations/` and `phenomena/` and explicitly account for three bidirectional dimensions:

### (a) What Lonergan's Explanatory Structures Clarify
Show specifically how an explanatory structure from Lonergan illuminates mechanisms, recurrent schemes, developmental bottlenecks, or systematic distortions in the contemporary phenomenon.
- A valid illumination reveals non-obvious structural relations (e.g., how a technical or institutional loop operates as a conditioned scheme of recurrence, how general bias privileges short-term commonsense practicality over long-term explanatory intelligibility, or how monetary flows cross between basic and surplus circuits).
- Mere redescription—swapping ordinary terms for Lonerganian synonyms without adding explanatory leverage—fails this test.

### (b) Where Structural Discontinuities and Category Mistakes Lie
State explicitly where Lonergan's categories do *not* map onto the phenomenon and guard against false equivalences:
- **Historical and institutional discontinuities:** Contemporary sociotechnical, financial, or scientific structures may introduce mechanisms absent from mid-20th-century examples (e.g., globalized algorithmic markets, large-scale probabilistic software systems, modern central-bank balance-sheet plumbing).
- **Category mistakes:** Identify tempting analogies that break down under explanatory scrutiny—for example, equating statistical token prediction or machine optimization with human *insight* (an act of understanding intelligible unity in data), equating speculative financial flows with *surplus* productive expansion without tracing actual productive circuits, or reducing structural institutional incentives to individual psychological *bias*.

### (c) What Open Questions or Tensions the Phenomenon Raises Back to Lonergan
Treat contemporary empirical and formal realities as a genuine critical partner, not passive material:
- Identify where contemporary evidence, formal modeling, or lived crises reveal under-specified areas, unresolved tensions, or limits in Lonergan's own framework (e.g., whether circulation analysis requires modification under intangible/software production and globalized capital accounts; how collective/distributed technical agency complicates Lonergan's subject-centered intentionality analysis; where contemporary cognitive science or political economy challenges his formulations).
- Distinguish between (i) an apparent tension resolved by reading Lonergan more carefully in his explanatory sense, and (ii) a genuine open problem requiring extension or revision beyond Lonergan's texts.

---

## 6. Quality Bar for Integrated Studies

Before treating an interpretation, phenomenon dossier, or correlation study as complete, check:
- **Provenance:** Every Lonergan claim has a verified `<book-id>:L<start>-L<end>` reference (no fabricated page numbers, no back-of-book index citations, clear separation of body/notes/editorial text/synthesis).
- **Empirical independence:** The contemporary phenomenon is intelligible and well-sourced on its own terms before Lonergan's categories are introduced.
- **Explanatory rigor:** Lonerganian terms are used in their implicitly defined relational sense, situated developmentally in their specific work(s).
- **Functional clarity:** Descriptive facts, explanatory models, historical development, dialectical conflicts, and normative evaluations are clearly distinguished.
- **Bidirectional honesty:** The correlation states both what Lonergan clarifies *and* where discontinuities, category mistakes, or reciprocal tensions remain open.
