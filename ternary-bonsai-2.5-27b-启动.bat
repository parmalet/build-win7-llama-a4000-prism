@echo off
REM =====================================================
REM  Ternary-Bonsai-2.5-27B PTQ1_0 (5.93GB, Qwen3.8-27B base)
REM  A4000 (sm_86) + Xeon W-2245, Win7 + driver 472.12
REM  ENGINE: PrismML llama.cpp fork (build-a4000-prism output)
REM          !! Stock llama.cpp / v1.0.0 CANNOT load PTQ1_0 !!
REM  Model ID (OpenAI API): ternary-bonsai-2.5-27b
REM =====================================================
REM  CRITICAL: use llama-server.exe from win7-a4000-prism.zip build,
REM  not the stock v1.0.0 build. PTQ1_0 needs the fork's ternary kernels.
REM
REM  Download (needs huggingface_hub CLI):
REM    hf download prism-ml/Ternary-Bonsai-2.5-27B-GGUF Ternary-Bonsai-2.5-27B-PTQ1_0.gguf --local-dir D:\models
REM  Reference: https://github.com/PrismML-Eng/Bonsai-demo (source of truth)
REM
REM  First run: edit MODEL path below. Template is EMBEDDED (--jinja only).
REM  License: Apache-2.0 (commercial use OK).
REM
REM  This is a REASONING model (default xhigh thinking).
REM  Profile below = DSH tool-call profile (thinking OFF, model-card
REM  "instruct/non-thinking" sampling). For thinking mode see bottom note.

set MODEL=D:\models\Ternary-Bonsai-2.5-27B-PTQ1_0.gguf

REM  --min-p 0        REQUIRED: llama.cpp defaults to 0.05, model card wants 0
REM  -np 1            one request at a time -> lower VRAM, stable tool calls
REM  -fa on           flash attention on (sm_86), needed for 27B KV
REM  -c 32768         32K context: full-attn KV @fp16 ~2GB, A4000 16GB has room
REM  --reasoning off + --reasoning-budget 0 : thinking OFF (avoids token burn)
REM  Instruct sampling (model card): temp 0.7 / top_p 0.80 / top_k 20 /
REM                                  presence_penalty 1.5 / repetition 1.0

llama-server.exe ^
  -m "%MODEL%" ^
  --alias ternary-bonsai-2.5-27b ^
  --jinja ^
  --reasoning off ^
  --reasoning-budget 0 ^
  -ngl 99 ^
  -fa on ^
  -c 32768 ^
  -np 1 ^
  -t 8 ^
  --min-p 0 ^
  --temp 0.7 --top-p 0.80 --top-k 20 --presence-penalty 1.5 --repeat-penalty 1.0 ^
  --seed 42 ^
  --host 127.0.0.1 --port 8083

REM -----------------------------------------------------
REM  THINKING profile (best quality, needs DSH max_tokens >= 4096):
REM    - delete the two --reasoning lines above
REM    - sampling -> --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 --presence-penalty 0 --repeat-penalty 1.0
REM    - reasoning effort defaults to xhigh; API can set "medium" for shorter output
REM    - "low" is NOT supported (behaves like xhigh)
REM  OOM fallback: -c 16384 ; or add --cache-type-k q8_0 --cache-type-v q8_0
REM  DSH on another machine: --host 0.0.0.0 and add --api-key YOUR_TOKEN
REM -----------------------------------------------------
pause
