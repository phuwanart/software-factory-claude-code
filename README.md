# Software Factory for Claude Code

โรงงานซอฟต์แวร์ที่ติดตั้งในโปรเจกต์ stack ไหนก็ได้ คุณวางแผนกับ Claude เป็นเอกสาร จากนั้น agents สร้างแต่ละ task เป็น pull request ที่ผ่าน checks และ review แล้ว และทุกอย่างเดินตาม git flow โดยไม่มีอะไรขึ้น production จนกว่าคุณจะ merge เอง

ต่อยอดจาก [Software Factory for Claude Code (v2)](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code-v2) ของ ZazenCodes ผ่าน [software-factory-rails](https://github.com/phuwanart/software-factory-rails) และใช้แนวปฏิบัติจาก [AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) ของ Anthropic

## ติดตั้ง

เปิด Claude Code ที่ root ของโปรเจกต์แล้ววาง:

```text
Install this software factory in this project. Follow INSTALL.md in:

https://github.com/phuwanart/software-factory-claude-code
```

agent จะถามสี่เรื่องก่อนเริ่ม แล้วคัดลอกไฟล์ เติม `factory/checks.sh` จาก CI ของคุณ ร่าง `docs/` จากโค้ดจริง และเปิด PR ให้ตรวจ รายละเอียดอยู่ใน [`INSTALL.md`](INSTALL.md)

โปรเจกต์ที่มี factory รุ่นก่อนอยู่แล้ว (รวมถึง software-factory-rails) ใช้ข้อความเดียวกัน agent จะทำตามหัวข้อ [Upgrade](INSTALL.md#upgrade) ซึ่งเก็บค่าที่โปรเจกต์ปรับไว้และประวัติงานเดิม

ต้องมี: repo บน GitHub, Claude Code 2.1.257 ขึ้นไป, `python3` 3.10 ขึ้นไป และ [`gh`](https://cli.github.com/) ที่ login แล้ว ถ้าโปรเจกต์มีหน้าเว็บ แนะนำให้มี `agent-browser` CLI ด้วย

## วงจรการทำงาน

```
/factory plan M1       คุยกับคุณ → intent → requirement, design → tasks    PR → คุณ merge
/factory issues M1     หนึ่ง issue ต่อหนึ่ง task
/factory run           สร้างทุก issue ในคิว                                  PR → factory merge เข้า develop
/factory close M1      ตรวจ milestone, เก็บบทเรียน, ย้ายเข้า archive         PR → คุณ merge
/factory release 1.0.0 develop → release/1.0.0 → main                       PR → คุณ merge แล้ว tag
```

แต่ละ issue ใน `/factory run` ผ่านขั้นตอนนี้:

```
intake ── NEEDS-INFO → ถามบน issue แล้วรอคำตอบ
   │      REJECT     → บอกเหตุผลบน issue
   ▼ ACCEPT พร้อมระดับความเสี่ยง
spec-writer → spec.md
   ▼
builder → commit, push, draft PR
   ▼            ▲
gate ────FAIL───┤  checks.sh ผ่าน, ไม่แตะไฟล์ที่ป้องกัน, ติ๊ก task แล้ว
   ▼ PASS       │
reviewers ──────┘  code เสมอ, ux กับ ui เมื่อมีหน้าจอ, security เมื่อแตะจุดเสี่ยง
   ▼
approver ── APPROVE  → sync กับ develop, ผ่าน gate อีกรอบ, merge (ชนกัน → กลับไป builder รอบใหม่)
         └─ ESCALATE → รอคุณ, label `factory:needs-human`
```

## คำสั่ง

| คำสั่ง | ทำอะไร |
|---|---|
| `/factory plan M<n>` | วางแผน milestone กับคุณ |
| `/factory issues M<n>` | เปิด issue จากแผนที่ merge แล้ว รันซ้ำได้โดยไม่ซ้ำ |
| `/factory run` | ทำทั้งคิว และทำต่อจากที่ค้าง |
| `/factory run <n>` | ทำ issue เดียว |
| `/factory close M<n>` | ปิด milestone |
| `/factory release <x.y.z>` | ออก release |
| `/factory hotfix <x.y.z> <อะไรพัง>` | แก้ production ด่วน |
| `/factory <อะไรก็ได้>` | ถามสถานะ, ให้ feedback, แจ้ง bug, เริ่ม feature |

## Docs-first

`docs/` เป็น source of truth ไม่ใช่ประวัติแชต

| ไฟล์ | เก็บอะไร | ใครแก้ |
|---|---|---|
| `docs/intent/M<n>.md` | ทำไมถึงทำ milestone นี้ | คุณ ตอน `plan` |
| `docs/requirement.md` | ผลิตภัณฑ์ต้องทำอะไร และข้อที่ยังไม่ตัดสิน | คุณ ตอน `plan` |
| `docs/decision.md` | ตัดสินใจเรื่องเล็กอะไรไว้ และเพราะอะไร (เรื่องใหญ่อยู่ใน `docs/adr/`) | คุณ ตอน `plan` และ `close` |
| `docs/design/`, `docs/adr/` | แต่ละส่วนทำงานอย่างไร และตัดสินใจอะไรไว้ | คุณ ตอน `plan` และ `close` |
| `docs/tasks/M<n>.md` | งานที่ builder ทำตาม | คุณ ตอน `plan` |
| `docs/progress.md` | task ไหนเสร็จแล้ว | builder ใน PR ของตัวเอง |
| `docs/cost.md` | ใช้ AI ไปเท่าไร ทั้งเงินและเวลา แยกราย job | `factory/bin/job` ใน PR ของแต่ละ job |
| `docs/architecture.md`, `docs/ui.md` | โค้ดและหน้าตาเป็นอย่างไรตอนนี้ | builder เมื่อโค้ดเปลี่ยน |

gate ไม่ให้ job ที่แก้หรือลบเอกสารแผนที่มีอยู่ผ่าน งานที่แผนไม่พอจะหยุดเป็น `BLOCKED` แล้วมาถามคุณ

## Git flow

| Branch | มาจาก | กลับไปที่ | ใคร merge |
|---|---|---|---|
| `main` | | มีแต่ release ที่ tag แล้ว | คุณเท่านั้น |
| `develop` | `main` | default branch ของ GitHub | factory หรือคุณ ผ่าน PR |
| `feature/*`, `factory/*` | `develop` | `develop` | คุณ, factory |
| `release/*` | `develop` | `main` แล้วกลับ `develop` | คุณ แล้ว script |
| `hotfix/*` | `main` | `main` แล้วกลับ `develop` | คุณ แล้ว script |

- `factory/bin/release` ทำ branch, `VERSION`, `CHANGELOG.md`, tag และการ merge กลับ
- `factory/bin/guard` เป็น hook ที่กัน agent commit บน หรือ push เข้า `main`/`develop` และสั่ง `gh pr merge` เอง
- guard เป็นรั้ว ไม่ใช่ sandbox ควรเปิด branch protection บน GitHub ด้วย ตัวติดตั้งจะเสนอให้

## Dashboard

```bash
cd factory && python3 -m http.server --bind 127.0.0.1
```

เปิด <http://localhost:8000/dashboard.html> ดูสถานะ ผล review ค่าใช้จ่าย และทุกไฟล์ที่แต่ละ job เขียน ค่าใช้จ่ายเป็นราคาเทียบเท่า API ไม่ใช่ยอดบิลของ subscription

## ก่อนใช้จริง

- factory เปิดและ merge PR จริง เริ่มด้วย `concurrency: 1` ใน `factory/config.json` และอ่านทุก PR จนกว่าจะไว้ใจ
- เปิด Claude Code ที่ root ของโปรเจกต์เสมอ ถ้าเปิดในโฟลเดอร์ย่อย hook จะไม่โหลด
- intake รันบน Fable หนึ่งครั้งต่อ issue บางแผนอาจคิดจาก usage credits
- factory ไม่ deploy

## พัฒนา repo นี้

```bash
python3 -m unittest discover -s test
```

[`DESIGN.md`](DESIGN.md) อธิบายว่าทำไมถึงออกแบบแบบนี้

## License

[GPLv3](LICENSE) เหมือนต้นฉบับของ [ZazenCodes](https://zazencodes.com/) ฉบับที่แจกจ่ายต่อต้องเป็น GPLv3 ด้วย ไฟล์ที่ติดตั้งในโปรเจกต์ของคุณก็เป็น GPLv3 เช่นกัน ตัวติดตั้งจึงคัดลอก license และ [`factory/NOTICE.md`](factory/NOTICE.md) ไปด้วย รายการที่แก้จากต้นฉบับอยู่ท้าย [`DESIGN.md`](DESIGN.md#ที่มาของโค้ด)
