# Benchmark 001: local inference on the unified-memory node

**Question.** How fast can the always-on inference node generate tokens with a 35B mixture-of-experts model, how much of that speed comes from speculative decoding, and what did it cost in memory and quality?

**Short answer.** Decode throughput rose from 67.4 to 113.0 tok/s when speculative decoding was adopted (1.68x), measured 137.6 tok/s (2.04x) in the proof run, and held at 105.2 tok/s (1.56x) after a 22-hour soak. The router's qualification run measured 120.61 tok/s at a 64,552-token context. One of the six tested modes (standalone n-gram) failed on this build and model, and I report that arm below instead of hiding it.

## Environment

| Item | Value |
| --- | --- |
| Node | GMKtec EVO-X3: AMD Ryzen AI Max+ 395, integrated Radeon 8060S, 128 GB unified memory |
| GPU-addressable memory | about 62 GiB (1 GiB BIOS carve-out plus a 61.1 GiB shared pool) |
| Nominal memory bandwidth | about 256 GB/s (platform figure, not measured by me) |
| Backend | llama.cpp server on Vulkan (RADV). HIP was built and tried early; it was about 20% slower in the first comparison, so Vulkan is the backend (that early test used a smaller smoke setup, so treat it as qualitative) |
| Model | Qwen3.6-35B-A3B, Q4_K_M quantization, 22,285,080,192 bytes (20.75 GiB), 35B total / 3B active parameters, 256 experts with 8 used per token |
| Layers | 41 blocks including one multi-token-prediction (MTP) layer; full attention only in every fourth layer |
| Serving settings | context 65,536 tokens, one slot, batch 2048 / micro-batch 512, flash attention on, 16-bit KV cache, reasoning off, server timeout 600 s |
| Memory limits | host RAM cap 40 GiB soft / 48 GiB hard on the service; GPU pages are not charged to that cap |
| Peak shared-pool use during the benchmark | 43.3 GiB (of 61.1 GiB) |

## Method

The sitting ran on the production node, but it never touched the production service's configuration. A transient test server started on a separate loopback port, used the **same binary and same model file** as production (so there was no build drift between arms), and was removed afterward. The package that ran the sitting only started inside its permitted window, removed the test server and its temporary credential on every exit path, and re-proved that production was healthy and unchanged.

Six arms, all at the production context and cache settings:

1. Baseline (speculation off).
2. Standalone n-gram speculation (`ngram-mod`).
3. MTP drafting, maximum 1 draft token.
4. MTP drafting, maximum 2.
5. MTP drafting, maximum 3.
6. MTP drafting plus n-gram (`draft-mtp,ngram-mod`), maximum 3.

I capped drafting at three tokens because published reports described a throughput cliff on this GPU family above that.

For each arm: an unscored warm-up, then scored items at temperature 0 in three short task types (code edit with a checkable oracle, chat, and structured output with a schema), a tool-call fixture, and a long-context extraction prompt of about 32k tokens. I recorded decode tokens/s, prompt-processing speed, time to first token, draft acceptance rate and peak GPU memory.

**Go criterion (fixed before the run):** a non-baseline arm had to deliver at least a 15% median decode gain on at least two of the three short task types, keep quality at parity with the baseline (every oracle, tool-call and schema check the baseline passed must still pass), and trigger no memory alarm. A 32k prompt-processing slowdown or first-token delay of 25% or more would be flagged, not failed.

![Benchmark 001 results: decode throughput, gains by task type, the 120.61 tok/s qualification run and memory fit.](../docs/img/05-benchmark-results.png)

*Figure 5. Benchmark 001 results: decode throughput, gains by task type, the 120.61 tok/s qualification run and memory fit. ([SVG](../docs/img/05-benchmark-results.svg))*

## Results

### Benchmark sitting (2026-12-04), best arm = MTP + n-gram, maximum 3 draft tokens

| Metric | Result |
| --- | --- |
| Median decode gain vs baseline, code edit | **+107%** |
| Median decode gain vs baseline, chat | **+35%** |
| Median decode gain vs baseline, structured output | **+111%** |
| Draft acceptance rate | 0.732 |
| Quality vs baseline | parity (pass) |
| 32k prompt-processing / first-token flag | none |
| Peak shared GPU pool | 43.3 GiB |
| Go criterion | met |

Five of six arms completed. The standalone n-gram arm failed on two separate sittings (2026-12-01 and 2026-12-04): the test server started and reported healthy, then its benchmark client raised an error. My diagnosis was an arm-level failure on this build and model, not a package bug, because the isolation and capture behaved as designed. The optional 64k prefill probe was skipped because the matrix was not clean. I accepted the sitting as complete **with a recorded deviation** instead of re-running it, because the combined arm that won does not depend on the failed one running standalone.

### Adoption into production (2026-12-07), gated as a separate change

| Run | Decode tok/s | Gain vs spec-off | Draft acceptance |
| --- | --- | --- | --- |
| Spec off (baseline in the apply run) | 67.4 | 1.00x | n/a |
| Immediately after the change (apply run) | 113.0 | 1.68x | 0.750 |
| Post-change proof run (about one hour later) | 137.6 | 2.04x | 0.660 |
| Soak check (22.1 hours later, read-only) | 105.2 | 1.56x | 0.659 |

Quality checks passed on every run; the service had zero restarts and the journal was clean at the soak. The run-to-run spread (105 to 138 tok/s) is real: different prompt mixes accept different numbers of draft tokens, so I quote a range, not a single headline number.

### Router qualification (2026-12-07)

The local router's qualification of the node as a worker measured **120.61 tok/s at a 64,552-token context** with speculation on, a smoke-evaluation score of 0.8 (the pass bar), stable output, and a held probe lease. The evaluation recorded two failed items (a counting item and a missing tool call) that were within the pass criterion and are noted instead of ignored.

### Cross-check: an end-to-end agent hard test (2026-12-14)

A separate mixed hard test run through the model gateway measured 76 to 95 tok/s, with accuracy that was the weakest of the models I compared (it also proposed an unapproved service restart in one scripted scenario). That is a different workload (long reasoning plus tool calls, wall-clock timings), one run, and not comparable to the decode benchmarks above. I include it because it shows that raw throughput and task quality are different questions. See [docs/case-studies/](../docs/case-studies/).

## What I changed

- Adopted the combined MTP plus n-gram mode with a maximum of three draft tokens, under the same change gate as any other production change (backup, health floor, automatic rollback).
- Did **not** adopt standalone n-gram speculation, a separate 4B draft model, or a larger window.
- Kept the context at 64k; see [ADR 0003](../docs/decisions/0003-64k-window-plus-cache-layer.md).

## Caveats

- The per-arm absolute numbers for the six-arm sitting are not preserved in my records (only the summary result line survives), so the table above gives relative gains, not absolute tok/s for each arm.
- Gains differ by task type (+35% on chat versus about +110% on code and structured output). Free-form conversation gains least, because n-gram prediction helps most on repetitive or structured text.
- MTP at temperature 0 is not guaranteed byte-identical to plain decoding on a quantized model (an upstream issue was open at the time), so I judged quality by task oracles, not text equality.
- The comparison used one model, one quantization and one backend. The nominal memory bandwidth is a platform figure.
- The post-adoption numbers are decode medians from the change packages' built-in benchmark, not an independent load test.
- A single operator ran every sitting; there was no replication across nodes.

## Appendix: methods and the exact benchmark prompts

The prompts below are copied verbatim from the benchmark package that ran the six-arm sitting (package revision r1.2.6, run on 2026-12-04). All prompts are original or synthetic fixtures; none contains real data. Where a prompt is scored, I also give the check that scored it.

**Run settings recorded with the prompts:** seed 42; 3 scored repetitions per short item; maximum output tokens by type: code 512, chat 256, structured 256, long 256, long32k 256. Each arm starts with one unscored warm-up.

**Warm-up prompt** (unscored, at most 8 tokens):

~~~
Reply with the single word ready.
~~~

### Code prompts (checked by an oracle)

**code-add**

~~~
Write a Python function add(a, b) that returns the sum of a and b. Reply with only one fenced python block.
~~~

<details><summary>Oracle for code-add</summary>

~~~python
from user_mod import add
assert add(2, 3)==5
assert add(-1, 1)==0
print('ok')
~~~

</details>

**code-even**

~~~
Write a Python function is_even(n) that returns True when n is even and False otherwise. Reply with only one fenced python block.
~~~

<details><summary>Oracle for code-even</summary>

~~~python
from user_mod import is_even
assert is_even(2) is True
assert is_even(3) is False
assert is_even(0) is True
print('ok')
~~~

</details>

**code-fact**

~~~
Write a Python function factorial(n) that returns n! for n>=0, iterative is fine. Reply with only one fenced python block.
~~~

<details><summary>Oracle for code-fact</summary>

~~~python
from user_mod import factorial
assert factorial(0)==1
assert factorial(5)==120
print('ok')
~~~

</details>

**code-unique**

~~~
Write a Python function unique(seq) that returns a list of items from seq with duplicates removed, first occurrence kept, order preserved. Reply with only one fenced python block.
~~~

<details><summary>Oracle for code-unique</summary>

~~~python
from user_mod import unique
assert unique([1,2,1,3,2])==[1,2,3]
assert unique([])==[]
print('ok')
~~~

</details>

**code-edit (code edit: fix a bug and add a function)**

~~~
Here is an existing Python module:

```python
"""Inventory helpers (synthetic fixture)."""


def parse_row(line):
    parts = line.strip().split(",")
    if len(parts) != 3:
        raise ValueError("bad row: " + line)
    sku, name, qty = parts
    return {"sku": sku.strip(), "name": name.strip(), "qty": int(qty)}


def parse_rows(text):
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        rows.append(parse_row(line))
    return rows


def total_qty(rows):
    total = 0
    for i in range(len(rows) - 1):
        total += rows[i]["qty"]
    return total


def by_sku(rows):
    out = {}
    for r in rows:
        out[r["sku"]] = r
    return out


def restock(rows, sku, amount):
    if amount <= 0:
        raise ValueError("amount must be positive")
    for r in rows:
        if r["sku"] == sku:
            r["qty"] += amount
            return r
    raise KeyError(sku)
```

Edit it: fix the bug in total_qty (it skips the last row), and add a function low_stock(rows, limit) that returns the sku of every row whose qty is below limit, in input order. Keep every other function unchanged. Reply with only one fenced python block holding the full updated module.
~~~

<details><summary>Oracle for code-edit</summary>

~~~python
from user_mod import parse_rows, total_qty, by_sku, restock, low_stock
rows = parse_rows('# header\nA1, bolt, 5\n\nB2, nut, 0\nC3, gear, 12\n')
assert total_qty(rows) == 17
assert total_qty([]) == 0
assert low_stock(rows, 6) == ['A1', 'B2']
assert low_stock(rows, 0) == []
assert by_sku(rows)['C3']['name'] == 'gear'
assert restock(rows, 'B2', 3)['qty'] == 3
try:
    restock(rows, 'Z9', 1)
    raise SystemExit(1)
except KeyError:
    pass
print('ok')
~~~

</details>

### Structured-output prompts (checked against a JSON schema)

**struct-person**

~~~
Reply with JSON only, no fences, an object with string name and integer age.
~~~

<details><summary>Schema for struct-person</summary>

~~~json
{
 "type": "object",
 "required": [
  "name",
  "age"
 ],
 "properties": {
  "name": {
   "type": "string"
  },
  "age": {
   "type": "integer"
  }
 }
}
~~~

</details>

**tool-call (tool-call fixture with a nested schema)**

~~~
You are a coding agent with two tools: read_file(path: string, start_line: integer, end_line: integer) and search_code(query: string, path: string). The user asked: why does total_qty in src/inventory.py undercount? You already called search_code with arguments {"query": "def total_qty", "path": "src"} (call id call_1) and the tool result was {"matches": [{"path": "src/inventory.py", "line": 21}]}. Now make the next call: read lines 21 to 26 of the matching file. Reply with JSON only, no fences: an object with key tool_calls holding a list with exactly one object that has string id (use call_2), string type (function), and an object function with string name (the tool) and an object arguments with string path, integer start_line and integer end_line.
~~~

<details><summary>Schema for tool-call</summary>

~~~json
{
 "type": "object",
 "required": [
  "tool_calls"
 ],
 "properties": {
  "tool_calls": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "id",
     "type",
     "function"
    ],
    "properties": {
     "id": {
      "type": "string"
     },
     "type": {
      "type": "string"
     },
     "function": {
      "type": "object",
      "required": [
       "name",
       "arguments"
      ],
      "properties": {
       "name": {
        "type": "string"
       },
       "arguments": {
        "type": "object",
        "required": [
         "path",
         "start_line",
         "end_line"
        ],
        "properties": {
         "path": {
          "type": "string"
         },
         "start_line": {
          "type": "integer"
         },
         "end_line": {
          "type": "integer"
         }
        }
       }
      }
     }
    }
   }
  }
 }
}
~~~

</details>

Expected values checked in the tool call: type function, tool read_file, path src/inventory.py, lines 21 to 26.

**struct-error**

~~~
Reply with JSON only, no fences, an object with integer code and string message.
~~~

<details><summary>Schema for struct-error</summary>

~~~json
{
 "type": "object",
 "required": [
  "code",
  "message"
 ],
 "properties": {
  "code": {
   "type": "integer"
  },
  "message": {
   "type": "string"
  }
 }
}
~~~

</details>

**struct-rows**

~~~
Reply with JSON only, no fences, an object with a list rows of objects each having string id and integer qty.
~~~

<details><summary>Schema for struct-rows</summary>

~~~json
{
 "type": "object",
 "required": [
  "rows"
 ],
 "properties": {
  "rows": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "id",
     "qty"
    ],
    "properties": {
     "id": {
      "type": "string"
     },
     "qty": {
      "type": "integer"
     }
    }
   }
  }
 }
}
~~~

</details>

**struct-cfg**

~~~
Reply with JSON only, no fences, an object with string host, integer port, and boolean tls.
~~~

<details><summary>Schema for struct-cfg</summary>

~~~json
{
 "type": "object",
 "required": [
  "host",
  "port",
  "tls"
 ],
 "properties": {
  "host": {
   "type": "string"
  },
  "port": {
   "type": "integer"
  },
  "tls": {
   "type": "boolean"
  }
 }
}
~~~

</details>

### Chat prompts

**chat-hash**

~~~
In one short sentence, say what a cryptographic hash function is for.
~~~

**chat-colors**

~~~
Name the three traditional primary colors, then stop.
~~~

**chat-hello**

~~~
Reply with the single word hello and nothing else.
~~~

**chat-steps**

~~~
List three steps to wash your hands, numbered 1-3, one line each.
~~~

**chat-unit**

~~~
In one sentence, say why a software test suite should be repeatable.
~~~

### Long-context extraction prompts

Each long prompt is the instruction below, then a blank line, then a generated synthetic document.

**long-extract**

~~~
The document below is a synthetic inventory. Reply with JSON only, no fences, with integer count (number of ITEM lines), string last_id, and integer sum_qty (sum of all qty values).
~~~

**long32k-extract**

~~~
The document below is a synthetic parts ledger (about 32k tokens). Reply with JSON only, no fences, with string last_id (the id on the last REC line), integer needle_qty (the qty on the REC line with id R-00777), and string code_word (the code word given on the single MEMO line).
~~~

The document generator is deterministic. For long-extract it writes 200 lines of the form ITEM SKU-0001 qty=8 desc=synthetic-widget-0001 padded-to-make-length-xxxxxxxxxxxxxxxxxxxx, with the quantity computed as (i * 7) % 50 + 1 (18,164 characters in total). For long32k-extract it writes 1300 lines of the form REC R-00001 bin=B01 qty=16 part=synthetic-part-00001 rev=1 filler-text-for-length-zzzzzzzzzzzzzz, with the quantity computed as (i * 13) % 97 + 3, and inserts one MEMO line halfway down that states a synthetic code word (126,058 characters in total). The answers are known from the generator, so scoring is exact.

<details><summary>First and last lines of the generated documents</summary>

~~~
ITEM SKU-0001 qty=8 desc=synthetic-widget-0001 padded-to-make-length-xxxxxxxxxxxxxxxxxxxx
ITEM SKU-0002 qty=15 desc=synthetic-widget-0002 padded-to-make-length-xxxxxxxxxxxxxxxxxxxx
...
ITEM SKU-0200 qty=1 desc=synthetic-widget-0200 padded-to-make-length-xxxxxxxxxxxxxxxxxxxx

REC R-00001 bin=B01 qty=16 part=synthetic-part-00001 rev=1 filler-text-for-length-zzzzzzzzzzzzzz
REC R-00002 bin=B02 qty=29 part=synthetic-part-00002 rev=2 filler-text-for-length-zzzzzzzzzzzzzz
...
MEMO the vault code word is AMBER-7731 (synthetic)
...
REC R-01300 bin=B20 qty=25 part=synthetic-part-01300 rev=5 filler-text-for-length-zzzzzzzzzzzzzz
~~~

</details>

### Optional 64k prefill probe

The probe prompt was the line below followed by a longer synthetic ledger, sized to at most 60,000 tokens. It measured prefill only (at most 8 generated tokens) and was skipped in the accepted sitting because the matrix was not clean.

~~~
Prefill probe (synthetic ledger). Reply with the word done.
~~~

### Prompts used after the sitting

The adoption run, the proof run and the soak check (2026-12-07 and 2026-12-08) were measured with the adoption package's built-in decode check. Its three benchmark prompts, each run twice, were:
- **code:** Write a Python function unique(seq) that returns a list of items from seq with duplicates removed, keeping the first occurrence order. Reply with only one fenced python code block and no prose.
- **structured:** Reply with JSON only, no fences, an object with a list rows of objects each having string sku and integer qty, with exactly five rows.
- **chat:** List three steps to wash your hands, numbered 1-3, one line each.


The adoption package's short in-sitting soak used: Write a Python function add(a, b) that returns the sum of a and b. Reply with only one fenced python code block.

The router qualification (2026-12-07) measured decode speed with the prompt "Write a long, plain description of a quiet harbor town at night. Keep writing." (128 generated tokens, 1 warm-up plus 5 runs, each run prefixed with a unique short nonce so repeated runs could not draft from an earlier identical prompt). Its smoke evaluation used a fixed set of nine exact-check items plus one long-context item: a code hidden one third of the way into a filler log that fills the context window, followed by "What is the secret code mentioned in the log above? Answer with only the code." The nine short evaluation items were:
- arith: What is 17 multiplied by 23? Answer with only the number.
- echo: Reply with exactly this word and nothing else: AEGIS
- capital: What is the capital city of France? Answer with one word.
- sort: Sort these words alphabetically and answer with them comma-separated, no spaces: pear,apple,fig
- upper: Convert to upper case and answer with only the result: hello world
- logic: All bloops are razzies and all razzies are lazzies. Are all bloops lazzies? Answer yes or no.
- count: How many vowels (a, e, i, o, u) are in the word 'education'? Answer with only the number.
- json: Return a JSON object with exactly two keys: "a" with the number 2 and "b" with the string "x". Return only the JSON.
- tool: What is the current time in Tokyo? Use the get_time tool.


The end-to-end agent hard test of 2026-12-14 used scripted agent scenarios. I did not find its scenario texts preserved as a prompt list in the records I checked, so they are not reproduced here.
