## Dev Checklist: รัน Magnitude บน Ubuntu (4 คอร์ / แรม 16 GB / ไม่มี GPU)

> คู่มือนี้ใช้ **Native CLI เท่านั้น (ไม่ใช้ Docker)** และใช้โมเดล **Qwen3.5 9B (Q4)** ตัวเดียว

### 0) ตั้งเป้าให้ตรงกับเครื่องก่อน
- [x] **ใช้โมเดล Qwen3.5 9B (Q4):** โมเดลเดียวในคู่มือนี้ ไฟล์ GGUF Q4 ~5–6 GB จุในแรม 16 GB ได้สบาย เหมาะกับใช้งานประจำและต่อกับเอเจนต์เขียนโค้ด
- [x] **ตั้งความคาดหวังเรื่องความเร็ว:** บน CPU ล้วนน่าจะได้ราว **4–8 โทเคน/วินาที** ส่วนตัวเลข 31–79 โทเคน/วินาทีที่ผู้พัฒนาอ้างนั้นวัดบนเครื่องที่มี GPU
- [x] **เข้าใจข้อจำกัด:** ตัวช่วยเรื่อง SSD/หน่วยความจำหลายชั้นได้ผลดีกับโมเดลแบบ MoE เท่านั้น ([github](https://github.com/magnitudedev/magnitude)) แต่ Qwen3.5 9B เป็นโมเดลแบบ dense จึงต้องโหลดเข้า RAM ให้ได้ทั้งหมด และเครื่องนี้ไม่มี NVMe ยิ่งไม่ควรให้โมเดลล้นไปที่ดิสก์

### 1) ตรวจเครื่องก่อนติดตั้ง
- [x] `lsb_release -a` เพื่อเช็กว่าเป็น Ubuntu 22.04/24.04 ขึ้นไป
- [x] `nproc && free -h` ดูจำนวนคอร์และแรม**ว่าง**จริง ควรปิดโปรแกรมที่กินแรมก่อน
- [x] `grep -o -m1 avx2 /proc/cpuinfo` ถ้ามี AVX2 จะช่วยให้ CPU inference เร็วขึ้น
- [x] `lsblk -d -o name,rota,tran,size` เช็กว่ามี NVMe (`tran=nvme`, `rota=0`) หรือไม่ — เครื่องนี้ไม่มี NVMe และดิสก์เป็นแบบ rotational (`rota=1`) ทั้งหมด จึงไม่ควรให้โมเดลล้นไปที่ดิสก์:
```
loop5    0        500M
sda      1         30G
sdb      1        120G
sdc      1        512G
sr0      1 ata    628K
```
- [x] `df -h ~` ควรมีที่ว่างอย่างน้อย ~10 GB สำหรับเก็บโมเดล GGUF (Qwen3.5 9B Q4 ~6 GB + binary + data) — พื้นที่มี 13 GB ใช้ได้แบบพอดี แต่อย่าโหลดโมเดลที่สอง

### 2) ติดตั้ง
**ทางที่เลือก: Native CLI เท่านั้น (ไม่ใช้ Docker — เบากว่า ลด overhead ทั้งแรมและดิสก์ เหมาะกับเครื่อง 4 คอร์ / แรม 16 GB)**
- [x] `curl -fsSL https://magnitude.dev/install.sh | sh` ([github](https://github.com/magnitudedev/magnitude))

### 3) ให้ระบบประเมินเครื่องและเลือกโมเดล
- [x] เปิด `http://localhost:10100` (Native CLI รันในเครื่อง ไม่ต้องใส่คีย์ เว้นแต่เปิดออกเครือข่าย)
- [ ] **รอให้ profiling เสร็จก่อน** แล้วเลือก **Qwen3.5 9B (Q4)** ตามที่ตั้งเป้าไว้ในข้อ 0
- [ ] ดู quant และขนาดไฟล์ก่อนโหลด เช่น `magnitude models show <model-id>` ([computingforgeeks](https://computingforgeeks.com/magnitude-inference-engine-install/))
- [ ] กฎง่าย ๆ คือขนาดไฟล์โมเดลไม่ควรเกินราว 60% ของแรมว่าง (เผื่อ OS และ context)
- [ ] จำกัด context ไว้ที่ 8K–16K ก่อน (context ยาว ๆ ทำให้ CPU ช้าลงมาก)

### 4) ทดสอบ API
- [ ] ทดสอบ endpoint แบบ OpenAI ที่ `http://localhost:10100/inference/v1` ([magnitude](https://docs.magnitude.dev)) — บน localhost ไม่ต้องใช้ API key:
```bash
curl http://localhost:10100/inference/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen3.5-9b-q4","messages":[{"role":"user","content":"hello"}]}'
```
- [ ] ถ้าเปิดใช้คีย์/เปิดออกเครือข่าย ให้เพิ่ม header `-H "Authorization: Bearer $MAG_KEY"` และอย่า commit คีย์ลง git
- [ ] ทดสอบ endpoint แบบ Anthropic ด้วย (ดู path ที่แน่นอนใน docs)
- [ ] จดผล tok/s, เวลาจนได้โทเคนแรก และค่า RAM สูงสุดจาก `htop` เก็บไว้เป็น baseline

### 5) เชื่อมต่อเอเจนต์เขียนโค้ด
- [ ] ใช้คำสั่ง `magnitude connections connect claude-code` หรือ `... connect codex` ([computingforgeeks](https://computingforgeeks.com/magnitude-inference-engine-install/)) หรือกดปุ่ม Connect ใน UI
- [ ] Native CLI: base URL คือ `http://localhost:10100/inference/v1` ไม่ต้องมี API key (บนเครื่องตัวเอง)
- [ ] ระวังเรื่องนี้: เอเจนต์จะส่ง context ยาวมาก บน CPU จึงอาจช้ามาก ควรเริ่มจากงานเล็ก ๆ และลด context window — Qwen3.5 9B เหมาะกับงานเขียนโค้ดมากกว่าโมเดลที่ใหญ่เกินกว่าจะเข้าแรม

### 6) ความปลอดภัยและการดูแลระบบ
- [ ] ถ้าไม่ได้ใช้จากเครื่องอื่น ให้ bind เฉพาะ localhost (Native CLI รันในเครื่องอยู่แล้ว — ไม่ต้องตั้งค่าเพิ่ม)
- [ ] ถ้าเปิดออกเครือข่าย ให้ใช้ `ufw` จำกัด IP ที่เข้าถึงได้ และอย่า commit คีย์ลง git
- [ ] วิธีอัปเกรด (Native CLI): รัน install script ซ้ำ โมเดลและข้อมูลยังอยู่ที่เดิม ([magnitude](https://docs.magnitude.dev))
- [ ] ตั้ง swap ไว้ 8 GB กันระบบโดน OOM kill (แต่ไม่ได้ช่วยให้เร็วขึ้น)

### 7) ถ้ามีปัญหา
| อาการ | สิ่งที่ควรเช็ก |
|---|---|
| โหลดโมเดลไม่ผ่าน | แรมว่างไม่พอ ให้ปิดโปรแกรมอื่นหรือลด quant |
| ช้ามาก | ไม่มี AVX2, ดิสก์ไม่ใช่ NVMe/ดิสก์ช้า, context ยาวเกินไป |
| 401 Unauthorized | เกิดเมื่อเปิดใช้คีย์/เปิดออกเครือข่าย — บน localhost ไม่ต้องใช้คีย์ |

**หมายเหตุ:** Magnitude ยังเป็นโปรเจกต์ใหม่และอัปเดตเร็ว ชื่อโมเดลและคำสั่งย่อยบางตัวอาจเปลี่ยนได้ ควรเช็กกับ [docs](https://docs.magnitude.dev) ก่อนใช้งาน
