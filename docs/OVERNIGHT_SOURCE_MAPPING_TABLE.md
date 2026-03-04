# Overnight Source Mapping Table -> Canonical Schema

_Date: 2026-02-16_

Canonical target schema reference: `schemas/canonical_document.schema.json`

## Canonical fields in scope
- `doc_id`
- `doc_type` (`paper` | `patent`)
- `title`
- `abstract`
- `pub_date`
- `language`
- `source`
- `identifiers.{doi, pmid, arxiv, patent_publication, patent_application, patent_family}`
- `sections[]` (`section_type`, `text`, optional pages)
- `claims[]` (`claim_no`, `text`, `independent`) for patents

---

## 1) OpenAlex (works)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | `id` | strip prefix URL -> stable OA id, fallback hash | e.g. `https://openalex.org/W...` |
| `doc_type` | `type` | map literature types -> `paper` | all OpenAlex works treated as paper |
| `title` | `display_name` | direct | required |
| `abstract` | `abstract_inverted_index` | reconstruct text from inverted index | empty string if missing |
| `pub_date` | `publication_date` | direct ISO date, else year->`YYYY-01-01` | normalize partial dates |
| `language` | `language` | direct, fallback `en`/`und` policy | configure default |
| `source` | constant | `openalex` | provenance source name |
| `identifiers.doi` | `doi` | normalize DOI (lowercase, strip URL) | optional |
| `sections[]` | title+abstract | create `title` and `abstract` sections | section minimum required by schema |

---

## 2) Crossref (works)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | `DOI` | `doi:{normalized_doi}` | deterministic key |
| `doc_type` | `type` | map article/proceedings/etc -> `paper` | no patent docs expected |
| `title` | `title[0]` | first non-empty title | array handling required |
| `abstract` | `abstract` | strip JATS/XML tags -> plain text | often missing |
| `pub_date` | `published-print` / `published-online` / `issued` | choose best available date parts | fill missing month/day with `01` |
| `language` | `language` | direct BCP-47-ish normalization | may be absent |
| `source` | constant | `crossref` |  |
| `identifiers.doi` | `DOI` | normalized DOI | primary identifier |
| `sections[]` | title + abstract | synthesize sections |  |

---

## 3) Semantic Scholar (Graph API)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | `paperId` | `s2:{paperId}` unless DOI-based merge overrides | stable source id |
| `doc_type` | `publicationTypes` | map to `paper` | non-paper types filtered out |
| `title` | `title` | direct |  |
| `abstract` | `abstract` | direct | can be null |
| `pub_date` | `publicationDate` or `year` | direct else year fallback |  |
| `language` | (often absent) | infer from metadata/text or set `und` | language weak spot |
| `source` | constant | `semantic_scholar` |  |
| `identifiers.doi` | `externalIds.DOI` | normalized DOI |  |
| `identifiers.arxiv` | `externalIds.ArXiv` | normalize arXiv id format | optional |
| `identifiers.pmid` | `externalIds.PubMed` | map to PMID | optional |
| `sections[]` | title + abstract | synthesize sections |  |

---

## 4) PubMed (NCBI E-utilities)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | `PMID` | `pmid:{PMID}` | deterministic |
| `doc_type` | database fixed | `paper` |  |
| `title` | `ArticleTitle` | direct (XML text flatten) |  |
| `abstract` | `Abstract/AbstractText[*]` | concatenate labeled blocks | preserve labels optionally |
| `pub_date` | `PubDate` (Year/Month/Day/MedlineDate) | normalize to ISO best effort | robust parser required |
| `language` | `Language` | first language code |  |
| `source` | constant | `pubmed` |  |
| `identifiers.pmid` | `PMID` | direct | primary |
| `identifiers.doi` | `ArticleIdList[IdType=doi]` | normalized DOI | optional |
| `sections[]` | title + abstract | synthesize sections |  |

---

## 5) arXiv (Atom API)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | entry id (`id` URL) | extract arXiv identifier | include version policy (`vN`) |
| `doc_type` | feed type | `paper` | preprint corpus |
| `title` | `title` | trim whitespace/newlines |  |
| `abstract` | `summary` | direct |  |
| `pub_date` | `published` | ISO date extraction |  |
| `language` | (not explicit) | default `en` or `und` policy | field typically absent |
| `source` | constant | `arxiv` |  |
| `identifiers.arxiv` | arXiv id | normalized id (`YYMM.NNNNN` or legacy) | primary |
| `identifiers.doi` | `arxiv:doi` | normalized DOI | optional |
| `sections[]` | title + abstract | synthesize sections |  |

---

## 6) Lens (patent + scholarly APIs)
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | Lens patent/scholar id | source-prefixed id (`lens_patent:...`) | keep original id for traceability |
| `doc_type` | document domain/type | patent docs -> `patent`, scholarly -> `paper` | connector should split flows |
| `title` | `title` | direct | multilingual handling needed |
| `abstract` | `abstract` | direct | may be missing for some records |
| `pub_date` | publication date field | normalize ISO |  |
| `language` | language field(s) | canonical BCP-47 normalization | multi-language possible |
| `source` | constant | `lens` |  |
| `identifiers.doi` | scholarly DOI fields | normalized DOI | when scholar mode used |
| `identifiers.patent_publication` | patent publication number | normalize country+number+kind | patent mode |
| `identifiers.patent_application` | application number | normalize office-specific formats | optional |
| `identifiers.patent_family` | family id | direct/normalized | key for dedup |
| `sections[]` | title + abstract + description excerpt | create section entries when present |  |
| `claims[]` | claims array/text | parse numbered claims, infer independence heuristically | quality depends on source completeness |

---

## 7) EPO OPS
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | publication reference (docdb/epodoc) | normalized `epo:{country}{doc}{kind}` | deterministic publication-level id |
| `doc_type` | OPS endpoint domain | `patent` |  |
| `title` | bibliographic invention-title | language preference fallback |  |
| `abstract` | abstract section | pick preferred language variant | may have multiple langs |
| `pub_date` | publication-reference date | normalize `YYYYMMDD` -> ISO |  |
| `language` | lang attributes | selected canonical language | multilingual records common |
| `source` | constant | `epo_ops` |  |
| `identifiers.patent_publication` | publication-reference | normalized | primary |
| `identifiers.patent_application` | application-reference | normalized | optional |
| `identifiers.patent_family` | family id/inpadoc family | map if available | critical for cross-source merge |
| `sections[]` | title/abstract/description | map each to section_type | description optional/budgeted |
| `claims[]` | claims endpoint payload | parse numbered claims; infer `independent` via dependency language | requires XML namespace-aware parsing |

---

## 8) USPTO PatentsView
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | `patent_id` | `uspto:{patent_id}` | US-focused |
| `doc_type` | endpoint | `patent` |  |
| `title` | `patent_title` | direct |  |
| `abstract` | `patent_abstract` | direct |  |
| `pub_date` | `patent_date` | direct ISO | grant date semantics |
| `language` | implicit | default `en` | usually not explicit field |
| `source` | constant | `uspto_patentsview` |  |
| `identifiers.patent_publication` | `patent_id` (+kind if available) | normalized US publication/grant reference |  |
| `identifiers.patent_application` | application fields if returned | normalize | may require joining endpoint data |
| `identifiers.patent_family` | family id fields (if available) | map when present | availability varies |
| `sections[]` | title + abstract | synthesize sections | limited full text |
| `claims[]` | (not primary in PatentsView metadata) | generally unavailable -> optional enrichment via other source | claims gap expected |

---

## 9) WIPO / PATENTSCOPE
| Canonical field | Source field(s) | Transform rule | Notes / gaps |
|---|---|---|---|
| `doc_id` | publication number | `wipo:{publication_number}` | PCT-centric |
| `doc_type` | corpus type | `patent` |  |
| `title` | title field | language selection strategy | multilingual |
| `abstract` | abstract field | preferred language fallback chain |  |
| `pub_date` | publication date | normalize to ISO |  |
| `language` | record language | normalize |  |
| `source` | constant | `wipo_patentscope` |  |
| `identifiers.patent_publication` | publication number | normalized | primary |
| `identifiers.patent_application` | application number | normalized |  |
| `identifiers.patent_family` | family reference (if present) | map if available | may require supplemental linkage |
| `sections[]` | title/abstract/description | section mapping |  |
| `claims[]` | claims text blocks | parse numbered claims | availability depends on document/full-text access |

---

## Cross-source mapping rules (must apply globally)

1. **Identifier normalization**
   - DOI: lowercase, strip `https://doi.org/` prefix.
   - PMID: numeric string.
   - arXiv: canonical id without URL; version handling policy configurable.
   - Patent publication/application: uppercase country prefix + normalized number + kind if known.

2. **Date normalization**
   - Convert partial dates to safe defaults (`YYYY-01-01`, `YYYY-MM-01`) with provenance note.

3. **Language normalization**
   - Canonicalize to BCP-47-like tags (`en`, `de`, `zh-CN` where possible).

4. **Sections synthesis**
   - At minimum create `title` and `abstract` sections to satisfy schema constraints.

5. **Patent claims parsing**
   - If claims exist, populate `claims[]`; infer `independent` with rule-based parser (contains/depends-on references).

---

## Google properties: compliance-safe notes only

### Google Scholar
- No official/public ingestion API suitable for automated large-scale harvesting.
- High ToS/compliance risk for scraping/automation.
- **Recommendation**: use OpenAlex + Crossref + Semantic Scholar + PubMed + arXiv as substitutes.

### Google Patents
- Avoid UI scraping connector.
- Prefer official/open channels already in backlog (Lens, EPO OPS, USPTO PatentsView, WIPO/PATENTSCOPE).
- If organization already uses Google patent datasets in a compliant data warehouse workflow, treat as offline enrichment input (not primary connector).
