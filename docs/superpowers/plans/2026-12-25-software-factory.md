# Software Factory for Claude Code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้าง factory ที่ติดตั้งได้ทุก stack มี docs-first และ git flow ที่บังคับด้วย script กับ hook

**Architecture:** คัดลอก `software-factory-rails` มาเป็นฐาน ถอดส่วน Rails แล้วเพิ่มสอง script (`guard`, `release`), การตรวจ progress ใน `gate` และไฟล์ skill สำหรับ plan/close/release

**Tech Stack:** Python 3.10+ standard library, bash, git, `gh`, Claude Code skills/agents/hooks

**Spec:** `docs/superpowers/specs/2026-12-25-software-factory-design.md`

## Global Constraints

- ฐาน: `~/Projects/software-factory-rails` ที่ commit `68709b9` (ใช้ `git archive` ไม่ใช่ working tree)
- คง `LICENSE` GPLv3 และเครดิต ZazenCodes
- ไม่เพิ่ม dependency; script เป็น Python standard library
- README, DESIGN ภาษาไทย; INSTALL, skills, agents, templates ภาษาอังกฤษ
- ห้ามเปลี่ยนบรรทัดแรกและหัวข้อ `##` ที่ `factory/bin/*` กับ `dashboard.html` อ่าน
- `base_branch: "develop"`, `production_branch: "main"`, `merge_method: "merge"`
- ไม่มีคำสั่งใดของ factory merge เข้า production branch
- รัน test ทั้งหมด: `python3 -m unittest discover -s test`

## Review Focus

- commit message หรือ heredoc มีข้อความ `git push origin main` → guard ต้องไม่บล็อก (Task 3)
- agent อยู่ใน worktree ของ job แต่ main checkout อยู่บน `develop` → commit ต้องผ่าน (Task 3)
- `finish` ล้มกลางทางแล้วรันซ้ำ → ไม่ tag ซ้ำ และทำต่อจนจบ (Task 4)
- hotfix ออกขณะมี release ค้าง → `ready` ของ release ดึง `main` เข้ามาก่อน หรือบอกว่า conflict (Task 4)
- release แรกที่ยังไม่มี tag → changelog ใช้ประวัติทั้งหมด ไม่ error (Task 4)

---

### Task 1: ฐานที่ไม่ผูกกับ stack

**Files:**
- Create: ทุกไฟล์จากฐาน ยกเว้น `README.md`, `DESIGN.md`, `INSTALL.md` (Task 6)
- Modify: `factory/config.json`, `factory/checks.sh`, `factory/bin/job`, `.claude/settings.json`, `.claude/agents/*.md`, `templates/docs/**`
- Test: `test/test_job.py`

**Interfaces:**
- Produces: config keys `base_branch`, `production_branch`; `cost_usd(job) -> float` ที่ไม่หยุดเมื่อไม่รู้ราคา

- [ ] **Step 1:** สร้าง branch `develop` จาก `main` แล้ว `feature/software-factory` จาก `develop`; แตกไฟล์จาก `git archive 68709b9`; commit เป็นฐานแยกต่างหาก
- [ ] **Step 2:** เขียน `test_unknown_model_is_skipped_with_a_warning`: transcript มี model ที่มีราคา (1,000,000 output token ของ `claude-haiku-5-5`) กับ `claude-future-9` → ได้ `0.5` และ stderr มี `claude-future-9`
- [ ] **Step 3:** รัน test ให้ fail ด้วย `SystemExit`
- [ ] **Step 4:** แก้ `cost_usd` ให้เตือนหนึ่งครั้งต่อ model แล้วข้าม; รันให้ผ่าน
- [ ] **Step 5:** config: ค่าตาม Global Constraints, `protected_paths` ตัด credentials ของ Rails และเพิ่ม `docs/intent/*`, เพิ่มราคา `claude-opus-5-6` (4/20/5/8/0.20) และ `claude-sonnet-5-6` (2/10/2.5/4/0.10)
- [ ] **Step 6:** `checks.sh` กลับเป็น placeholder ที่ exit 1; `settings.json` ห้ามอ่าน `.env`, `.env.*`, `*.pem`, `*.key`
- [ ] **Step 7:** agents: แทนกฎ Rails/Hotwire/Tailwind ด้วยกฎทั่วไปที่ให้ผลเดียวกัน (N+1, migration ที่ย้อนไม่ได้, สิทธิ์เข้าถึง, state ของหน้า, design tokens) และให้ใช้คำสั่ง dev server จาก `CLAUDE.md`; จุดที่ตัวติดตั้งต้องเติมใช้ `<fill: ...>`
- [ ] **Step 8:** templates: ตัด Rails และบล็อก trunk; เพิ่ม `templates/docs/intent/_template.md` หัวข้อ `Problem`, `Outcome`, `Users and systems`, `Constraints`, `Open questions` และบรรทัด `Status: draft | accepted`
- [ ] **Step 9:** ตรวจ `grep -rniE 'rails|rubocop|brakeman|hotwire|turbo|stimulus|tailwind|minitest|rspec|gemfile' .claude factory templates` ไม่พบอะไร และ test ผ่านทั้งหมด; commit

### Task 2: gate ตรวจ progress

**Files:** Modify `factory/bin/gate`; Test `test/test_gate.py`

**Interfaces:**
- Produces: `progress_missing(job: dict, worktree) -> str | None` คืน task id ที่ยังไม่ติ๊ก

- [ ] **Step 1:** เขียน test: title `M1-T1: Add x` กับ `- [ ] M1-T1 Add x` → `"M1-T1"`; `- [x] M1-T1 Add x` → `None`; ติ๊กแค่ `M1-T10` → `"M1-T1"`; ไม่มีไฟล์ → `"M1-T1"`; title `Fix typo` → `None`
- [ ] **Step 2:** รันให้ fail
- [ ] **Step 3:** เขียนฟังก์ชัน และให้ `gate()` เป็น `FAIL` พร้อมบรรทัดใน Summary `docs/progress.md: M1-T1 isn't ticked`
- [ ] **Step 4:** รันให้ผ่าน; commit

### Task 3: guard hook

**Files:** Create `factory/bin/guard`; Modify `.claude/settings.json`; Test `test/test_guard.py`

**Interfaces:**
- Produces: `blocked(command: str, cwd: str) -> str | None` คืนเหตุผล; CLI อ่าน event JSON จาก stdin, exit 2 พร้อมเหตุผลใน stderr เมื่อบล็อก

- [ ] **Step 1:** เขียน test บน git repo ชั่วคราวที่มี `main`, `develop`, `feature/x` และ worktree บน `factory/001-a`
  - บล็อก: `git commit -m x`, `git merge feature/x`, `git cherry-pick abc`, `git revert abc` บน `develop`; `git push` บน `develop`; `git push origin main`, `git push origin HEAD:main`, `git push origin +develop`, `git push origin --delete main`, `git push --all`, `git push --mirror` จาก `feature/x`; `gh pr merge 3`; `git add a && git commit -m x` บน `develop`
  - ผ่าน: commit บน `feature/x`; `cd <worktree> && git commit -m x` และ `git -C <worktree> commit -m x` ขณะ cwd อยู่บน `develop`; `git merge --ff-only origin/develop` บน `develop`; `git push -u origin factory/001-a`; `git commit -m "git push origin main"` บน `feature/x`; commit ใน repo อื่นที่อยู่บน `main`; คำสั่งที่ parse ไม่ได้
- [ ] **Step 2:** รันให้ fail
- [ ] **Step 3:** เขียน `guard`: แยก token ด้วย `shlex.shlex(command, posix=True, punctuation_chars=True)` ตัดเป็นคำสั่งย่อยที่ตัวคั่น ตาม `cd` และ `-C`; เทียบ repo ด้วย `git rev-parse --git-common-dir`; ชื่อ branch จาก config
- [ ] **Step 4:** ผูกใน `settings.json`: `PreToolUse`, matcher `Bash`, command `"$CLAUDE_PROJECT_DIR"/factory/bin/guard`
- [ ] **Step 5:** รันให้ผ่าน และป้อน event JSON จริงผ่าน stdin ตรวจ exit 2 กับ 0; commit

### Task 4: release script

**Files:** Create `factory/bin/release`; Test `test/test_release.py`

**Interfaces:**
- Consumes: config `base_branch`, `production_branch`; `factory/checks.sh`
- Produces CLI:
  - `release start <x.y.z>`: worktree `.worktrees/release-<x.y.z>` บน `release/<x.y.z>` จาก `origin/develop`, `VERSION`, `CHANGELOG.md`, commit, push, draft PR เข้า `main`
  - `release hotfix <x.y.z> "<summary>"`: แบบเดียวกันบน `hotfix/<x.y.z>` จาก `origin/main`, summary เป็นชื่อ PR และรายการใน changelog
  - `release ready <x.y.z>`: ต้อง clean; merge `origin/main` เข้า branch, รัน `checks.sh`, push, `gh pr ready`
  - `release finish <x.y.z>`: ต้อง `MERGED`; tag `v<x.y.z>` ที่ merge commit, push tag, merge `origin/main` และ `origin/develop` เข้า branch, รัน checks, PR เข้า `develop`, `gh pr merge --merge`, ลบ worktree และ branch

- [ ] **Step 1:** เขียน test กับ bare origin ชั่วคราวและ `gh` ปลอมบน `PATH` ที่เก็บ PR ใน JSON และ merge จริงบน origin
  - `start 1.0.0` แบบไม่มี tag: `VERSION` เป็น `1.0.0`, changelog มี `## [1.0.0] - <วันที่>` กับ `- Add x (#1)` จาก merge commit และยังมี `## [Unreleased]`, PR เป็น draft base `main`, checkout หลักไม่เปลี่ยน
  - ปฏิเสธ: `1.0`, version ไม่สูงกว่า tag ล่าสุด, มี `release/*` ค้างบน origin
  - `ready` เมื่อ checks fail → exit 1 และ PR ยังเป็น draft; มี conflict กับ `main` → exit 1 และ worktree ไม่ค้างกลาง merge
  - `finish` ก่อน merge → exit 1 และไม่มี tag; หลัง merge → tag อยู่ที่ merge commit, `origin/develop` มี `VERSION` ใหม่และมี tag เป็น ancestor, worktree หาย
  - `finish` ซ้ำหลัง checks fail รอบแรก → รอบสองจบได้ และมี tag เดียว
  - hotfix: branch จาก `main` ไม่มี commit ที่อยู่แค่ใน `develop`; ออกขณะ release ค้าง แล้ว `ready` ของ release มี commit ของ hotfix
- [ ] **Step 2:** รันให้ fail
- [ ] **Step 3:** เขียน script; changelog ใช้ `git log --first-parent` ตั้งแต่ tag ล่าสุด ใช้บรรทัดแรกของ body เป็นชื่อเมื่อเป็น `Merge pull request #<n>` และข้าม PR จาก `release/*`, `hotfix/*`
- [ ] **Step 4:** รันให้ผ่าน; commit

### Task 5: คำสั่ง skill

**Files:** Modify `.claude/skills/factory/SKILL.md`; Create `.claude/skills/factory/milestones.md`, `.claude/skills/factory/release.md`; Test `test/test_docs.py`

**Interfaces:**
- Consumes: CLI ของ `release`, `issues`; templates จาก Task 1

- [ ] **Step 1:** เขียน `test_docs.py`: ทุก path `factory/bin/*`, `docs/*` template และไฟล์ skill ที่ SKILL อ้างมีอยู่จริง; frontmatter ของ agents มีเฉพาะ `name`, `description`, `tools`, `model`, `hooks`
- [ ] **Step 2:** `milestones.md`: `plan` ทำใน worktree `feature/plan-m<n>` จาก `origin/develop`, ถามทีละเรื่องด้วย `AskUserQuestion`, ให้ยืนยัน intent ก่อนเขียน requirement/design/tasks, เปิด PR แล้วรอคน merge; `close` ต้องมีทุก task ติ๊กแล้ว, รายงานจำนวนรอบจาก `job summary`, เสนอ learnings และข้อแก้ `CLAUDE.md` สำหรับความผิดพลาดที่เกิดซ้ำ, ย้ายเข้า `docs/archive/`, เปิด PR
- [ ] **Step 3:** `release.md`: ลำดับ start → ให้คนดู changelog และแก้ version ใน manifest ถ้า `CLAUDE.md` ระบุ → ready → คน merge → finish; hotfix เพิ่ม test ที่ fail ก่อนแก้
- [ ] **Step 4:** `SKILL.md`: เพิ่มคำสั่งและชี้ไปสองไฟล์นั้น; feature ใหม่จาก `/factory <anything>` เสนอ `plan` แทนการเปิด issue
- [ ] **Step 5:** รัน test ให้ผ่าน; commit

### Task 6: ตัวติดตั้งและเอกสาร

**Files:** Create `INSTALL.md`, `README.md`, `DESIGN.md`; Modify `test/test_docs.py`

- [ ] **Step 1:** เพิ่ม test ว่ารายชื่อไฟล์ใน INSTALL ตรงกับไฟล์จริงใน `.claude/`, `factory/`, `templates/docs/`
- [ ] **Step 2:** INSTALL: ตรวจเครื่องมือ → ถามว่าแอปมีไว้ทำอะไร → สร้างและ push `develop` จาก production branch หลังขออนุญาต → `feature/install-factory` → คัดลอก → เติม `checks.sh` จาก CI → จัดการฐานข้อมูล, secrets, port ต่อ worktree → ร่าง docs จากโค้ดจริง → `VERSION`/`CHANGELOG.md` → ตรวจใน worktree ใหม่ → PR; เสนอตั้ง default branch และ branch protection โดยถามก่อน
- [ ] **Step 3:** README และ DESIGN ภาษาไทย: วิธีใช้, เหตุผล, ตาราง playbook → factory, สิ่งที่ไม่ทำ, เครดิตและรายการที่แก้ตาม GPLv3
- [ ] **Step 4:** รัน test; commit

### Task 7: ลองติดตั้งจริงในเครื่อง

- [ ] **Step 1:** ใน scratchpad สร้างโปรเจกต์ Python เล็ก ๆ กับ bare origin ทำตามส่วนคัดลอกและตรวจของ INSTALL โดยใช้ `gh` ปลอม
- [ ] **Step 2:** รัน job หนึ่งตัวตั้งแต่ `create` ถึง `merge` โดยเขียนไฟล์ของ agents เอง: gate fail เมื่อยังไม่ติ๊ก progress, ผ่านเมื่อติ๊ก, จบที่ `merged`
- [ ] **Step 3:** รัน `release start` → `ready` → merge → `finish`
- [ ] **Step 4:** แก้สิ่งที่พบพร้อม test; รัน test ทั้งหมด; commit; รายงานว่ายังไม่ได้ทดสอบกับ GitHub และ agents จริง
