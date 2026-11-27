import tkinter as tk
from tkinter import ttk, messagebox

# Aviyonikte en sik kullanilan Octal Label listesi ve birimleri
LABELS = {
    "203": ("Altitude", "ft"),
    "204": ("Vertical Speed", "ft/min"),
    "205": ("Mach Number", "Mach"),
    "206": ("Airspeed", "knots"),
    "310": ("GPS Latitude", "deg"),
    "311": ("GPS Longitude", "deg"),
    "320": ("Magnetic Heading", "deg"),
    "350": ("Fault / BITE Error", ""),
    "356": ("Free Word / Text", ""),
}

SDI_LIST = [
    "0 - All Systems",
    "1 - System 1 (Captain)",
    "2 - System 2 (First Officer)",
    "3 - System 3 (Backup)",
]

SSM_LIST = [
    "3 - Healthy / Normal",
    "0 - Sensor Fault!",
    "1 - Data Not Ready",
    "2 - Test Mode",
]


def reverse_8bits(val):
    # Gercek ARINC 429 hattinda Label bitleri (1-8) ters sirayla gonderilir
    return int(f"{val & 0xFF:08b}"[::-1], 2)


def add_odd_parity(word_31, break_parity=False):
    # Ilk 31 bitteki '1' sayisini sayar; ciftse 32. bite '1' koyup tek (odd) yapar
    word = word_31 & 0x7FFFFFFF
    ones = bin(word).count("1")
    parity = 1 if (ones % 2 == 0) else 0
    if break_parity:
        parity ^= 1
    return word | (parity << 31)


def split_32_bits(word):
    b = f"{word:032b}"
    return f"P:{b[0]} | SSM:{b[1:3]} | DATA:{b[3:22]} | SDI:{b[22:24]} | LABEL:{b[24:32]}"


class Arinc429BenchTool:
    def __init__(self, root):
        self.root = root
        self.root.title("ARINC 429 Avionics Bench Tool - Student Project")
        self.root.geometry("900x790")
        self.root.configure(bg="#ececec")

        self.packets = []
        self.scope_index = 0
        self.generated_hex = ""

        self.setup_ui()
        self.do_encode(auto_send=True)

    def setup_ui(self):
        # Ust baslik
        top_bar = tk.Frame(self.root, bg="#2b3e50", pady=8)
        top_bar.pack(fill="x")
        tk.Label(
            top_bar,
            text="ARINC 429 Encoder / Decoder & Differential Bus Monitor",
            font=("Tahoma", 12, "bold"),
            bg="#2b3e50",
            fg="white",
        ).pack()

        # ================= 1. ENCODER (VERICI) =================
        enc = tk.LabelFrame(
            self.root,
            text=" 1. Transmitter / Sensor (Create Packet) ",
            font=("Tahoma", 9, "bold"),
            bg="#ececec",
            fg="#1f3a52",
            padx=10,
            pady=8,
        )
        enc.pack(fill="x", padx=12, pady=(8, 4))

        # Mod ve Hat Hizi secimi
        row1 = tk.Frame(enc, bg="#ececec")
        row1.pack(fill="x", pady=(0, 6))

        tk.Label(row1, text="Data Mode:", bg="#ececec", font=("Tahoma", 9, "bold")).pack(side="left")
        self.mode = tk.StringVar(value="number")
        for text, val in [("Number", "number"), ("Fault / Error", "fault"), ("Free Word", "text")]:
            tk.Radiobutton(
                row1,
                text=text,
                variable=self.mode,
                value=val,
                command=self.on_mode_change,
                bg="#ececec",
                font=("Tahoma", 9),
            ).pack(side="left", padx=6)

        # High Speed / Low Speed secimi
        tk.Label(row1, text="   |   Bus Speed:", bg="#ececec", font=("Tahoma", 9, "bold")).pack(side="left", padx=(8, 4))
        self.speed_var = tk.StringVar(value="high")
        tk.Radiobutton(
            row1,
            text="High (100 kbps)",
            variable=self.speed_var,
            value="high",
            command=self.draw_waveform,
            bg="#ececec",
            font=("Tahoma", 9),
        ).pack(side="left", padx=4)
        tk.Radiobutton(
            row1,
            text="Low (12.5 kbps)",
            variable=self.speed_var,
            value="low",
            command=self.draw_waveform,
            bg="#ececec",
            font=("Tahoma", 9),
        ).pack(side="left", padx=4)

        # Label, SDI, SSM kutulari
        row2 = tk.Frame(enc, bg="#ececec")
        row2.pack(fill="x", pady=4)

        tk.Label(row2, text="Label (Octal):", bg="#ececec").pack(side="left")
        self.label_combo = ttk.Combobox(
            row2,
            values=[f"{k} - {v[0]}" for k, v in LABELS.items()],
            width=22,
        )
        self.label_combo.set("203 - Altitude")
        self.label_combo.pack(side="left", padx=(4, 10))

        tk.Label(row2, text="SDI:", bg="#ececec").pack(side="left")
        self.sdi_combo = ttk.Combobox(row2, values=SDI_LIST, state="readonly", width=23)
        self.sdi_combo.current(1)
        self.sdi_combo.pack(side="left", padx=(4, 10))

        tk.Label(row2, text="SSM:", bg="#ececec").pack(side="left")
        self.ssm_combo = ttk.Combobox(row2, values=SSM_LIST, state="readonly", width=21)
        self.ssm_combo.current(0)
        self.ssm_combo.pack(side="left", padx=(4, 0))

        # Deger girisi + Secenekler + Encode butonu
        row3 = tk.Frame(enc, bg="#ececec")
        row3.pack(fill="x", pady=(8, 4))

        self.input_lbl = tk.Label(row3, text="Value:", bg="#ececec", font=("Tahoma", 9, "bold"))
        self.input_lbl.pack(side="left")

        self.entry_val = tk.Entry(row3, width=22, font=("Consolas", 10), bg="white")
        self.entry_val.insert(0, "10000")
        self.entry_val.pack(side="left", padx=(6, 10))

        self.bad_parity = tk.BooleanVar(value=False)
        tk.Checkbutton(
            row3,
            text="Break Parity (Noise)",
            variable=self.bad_parity,
            bg="#ececec",
            fg="#b00020",
            font=("Tahoma", 9),
        ).pack(side="left", padx=4)

        self.rev_label = tk.BooleanVar(value=False)
        tk.Checkbutton(
            row3,
            text="Reverse Label (Real Bus)",
            variable=self.rev_label,
            command=lambda: self.do_encode(auto_send=True),
            bg="#ececec",
            fg="#1f3a52",
            font=("Tahoma", 9),
        ).pack(side="left", padx=4)

        tk.Button(
            row3,
            text="Encode & Send ↓",
            command=lambda: self.do_encode(auto_send=True),
            bg="#2b5b84",
            fg="white",
            font=("Tahoma", 9, "bold"),
            padx=12,
        ).pack(side="right")

        self.enc_box = tk.Text(enc, height=3, bg="white", fg="#111111", font=("Consolas", 9), relief="sunken", bd=1, padx=6, pady=4)
        self.enc_box.pack(fill="x", pady=(4, 0))
        self.enc_box.config(state="disabled")

        # ================= 2. OSILOSKOP VE VOLTMETRE =================
        scope_frame = tk.LabelFrame(
            self.root,
            text=" 2. Twisted Pair Wire Signal (A & B Lines) & Voltmeter ",
            font=("Tahoma", 9, "bold"),
            bg="#ececec",
            fg="#1f3a52",
            padx=10,
            pady=6,
        )
        scope_frame.pack(fill="x", padx=12, pady=4)

        scope_top = tk.Frame(scope_frame, bg="#ececec")
        scope_top.pack(fill="x", pady=(0, 4))

        self.scope_info = tk.Label(scope_top, text="Packet 1/1", bg="#ececec", font=("Consolas", 9, "bold"))
        self.scope_info.pack(side="left")

        tk.Button(scope_top, text="Next >", command=self.next_packet, font=("Tahoma", 8), padx=8).pack(side="right", padx=(4, 0))
        tk.Button(scope_top, text="< Prev", command=self.prev_packet, font=("Tahoma", 8), padx=8).pack(side="right")

        # Sinyal cizim alani
        self.canvas = tk.Canvas(scope_frame, width=856, height=175, bg="#16191d", highlightthickness=1, highlightbackground="#888888")
        self.canvas.pack()
        self.canvas.bind("<Motion>", self.on_scope_hover)

        # Alt bilgi: Hiz suresi ve canli diferansiyel voltmetre
        meter_bar = tk.Frame(scope_frame, bg="#dfe4ea", pady=4, padx=8, relief="groove", bd=1)
        meter_bar.pack(fill="x", pady=(4, 0))

        self.timing_lbl = tk.Label(meter_bar, text="Speed: 100 kbps | 1 Bit = 10 us | 32-Bit Word = 0.32 ms", bg="#dfe4ea", font=("Consolas", 9))
        self.timing_lbl.pack(side="left")

        self.volt_lbl = tk.Label(
            meter_bar,
            text="Hover on a bit to measure Voltmeter (Va - Vb)",
            bg="#dfe4ea",
            fg="#1f3a52",
            font=("Consolas", 9, "bold"),
        )
        self.volt_lbl.pack(side="right")

        # ================= 3. DECODER (ALICI BILGISAYAR) =================
        dec = tk.LabelFrame(
            self.root,
            text=" 3. Receiver Computer (Decode & Safety Check) ",
            font=("Tahoma", 9, "bold"),
            bg="#ececec",
            fg="#1f3a52",
            padx=10,
            pady=8,
        )
        dec.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        d_top = tk.Frame(dec, bg="#ececec")
        d_top.pack(fill="x", pady=(0, 6))

        tk.Label(d_top, text="Hex / Binary:", bg="#ececec").pack(side="left")
        self.dec_entry = tk.Entry(d_top, font=("Consolas", 10), bg="white")
        self.dec_entry.pack(side="left", fill="x", expand=True, padx=6)

        self.read_dropped = tk.BooleanVar(value=False)
        tk.Checkbutton(
            d_top,
            text="Read Dropped Packets",
            variable=self.read_dropped,
            command=self.do_decode,
            bg="#ececec",
            font=("Tahoma", 9),
        ).pack(side="left", padx=(0, 6))

        tk.Button(d_top, text="Decode", command=self.do_decode, bg="#2e7d32", fg="white", font=("Tahoma", 9, "bold"), padx=12).pack(side="left", padx=(0, 4))
        tk.Button(d_top, text="Clear", command=self.clear_all, font=("Tahoma", 9), padx=8).pack(side="left")

        self.dec_box = tk.Text(dec, height=10, bg="white", fg="#111111", font=("Consolas", 10), relief="sunken", bd=1, padx=8, pady=6)
        self.dec_box.pack(fill="both", expand=True)
        self.dec_box.config(state="disabled")

    def on_mode_change(self):
        m = self.mode.get()
        self.entry_val.delete(0, tk.END)
        if m == "number":
            self.input_lbl.config(text="Value:")
            self.entry_val.insert(0, "10000")
            self.label_combo.set("203 - Altitude")
            self.ssm_combo.current(0)
            self.sdi_combo.config(state="readonly")
        elif m == "fault":
            self.input_lbl.config(text="Fault / Error:")
            self.entry_val.insert(0, "404")
            self.label_combo.set("350 - Fault / BITE Error")
            self.ssm_combo.current(1)
            self.sdi_combo.config(state="readonly")
        elif m == "text":
            self.input_lbl.config(text="Free Word:")
            self.entry_val.insert(0, "ERGENE-CORE")
            self.label_combo.set("356 - Free Word / Text")
            self.ssm_combo.current(0)
            self.sdi_combo.config(state="disabled")

    def do_encode(self, auto_send=True):
        try:
            m = self.mode.get()
            label_oct = self.label_combo.get().split("-")[0].strip()
            label_int = int(label_oct, 8)
            if not (0 <= label_int <= 0xFF):
                raise ValueError("Octal Label 000 ile 377 arasinda olmali.")

            wire_label = reverse_8bits(label_int) if self.rev_label.get() else label_int
            sdi = int(self.sdi_combo.get().split("-")[0].strip())
            ssm = int(self.ssm_combo.get().split("-")[0].strip())
            corrupt = self.bad_parity.get()
            val_str = self.entry_val.get().strip()

            if not val_str:
                raise ValueError("Gonderilecek deger bos birakilamaz.")

            out_lines = []
            hex_items = []
            self.packets = []

            is_num = False
            num_val = 0
            if m in ("number", "fault"):
                try:
                    num_val = int(val_str)
                    is_num = True
                except ValueError:
                    if m == "number":
                        raise ValueError("Number modunda tam sayi girmelisin (orn: 10000 veya -150).")
                    is_num = False

            if is_num:
                if not (-262144 <= num_val <= 262143):
                    raise ValueError("Sayi -262144 ile 262143 arasinda olmali.")
                # Bit kaydirma (<<) ve birlestirme (|) ile 32-bit paket olusturma
                raw = wire_label | (sdi << 8) | ((num_val & 0x7FFFF) << 10) | (ssm << 29)
                word = add_odd_parity(raw, break_parity=corrupt)
                hx = f"0x{word:08X}"
                hex_items.append(hx)
                self.packets.append((f"{hx} ({val_str})", word))
                out_lines.append(f"Hex    : {hx}")
                out_lines.append(f"32 Bits: [{split_32_bits(word)}]")
            else:
                # Metinleri 3'er karakterlik paketlere boler (her harf 7-bit ISO-5)
                for i in range(0, len(val_str), 3):
                    part = val_str[i : i + 3]
                    c0 = ord(part[0]) & 0x7F if len(part) > 0 else 0
                    c1 = ord(part[1]) & 0x7F if len(part) > 1 else 0
                    c2 = ord(part[2]) & 0x7F if len(part) > 2 else 0
                    payload = (c2 << 14) | (c1 << 7) | c0
                    raw = wire_label | (payload << 8) | (ssm << 29)
                    word = add_odd_parity(raw, break_parity=corrupt)
                    hx = f"0x{word:08X}"
                    hex_items.append(hx)
                    self.packets.append((f"{hx} ('{part}')", word))
                    out_lines.append(f"Packet {i//3 + 1} ('{part}'): {hx} -> [{split_32_bits(word)}]")

            self.generated_hex = " ".join(hex_items)
            self.write_box(self.enc_box, "\n".join(out_lines))

            self.scope_index = 0
            self.draw_waveform()

            if auto_send:
                self.dec_entry.delete(0, tk.END)
                self.dec_entry.insert(0, self.generated_hex)
                self.do_decode()

        except Exception as err:
            messagebox.showerror("Giris Hatasi", str(err))

    def prev_packet(self):
        if self.packets:
            self.scope_index = (self.scope_index - 1) % len(self.packets)
            self.draw_waveform()

    def next_packet(self):
        if self.packets:
            self.scope_index = (self.scope_index + 1) % len(self.packets)
            self.draw_waveform()

    def draw_waveform(self):
        self.canvas.delete("all")

        # High Speed (100 kbps) vs Low Speed (12.5 kbps) sure hesabi
        if self.speed_var.get() == "high":
            self.timing_lbl.config(text="Speed: 100 kbps (High) | 1 Bit = 10 us | Full 32-Bit Packet = 0.32 ms")
        else:
            self.timing_lbl.config(text="Speed: 12.5 kbps (Low) | 1 Bit = 80 us | Full 32-Bit Packet = 2.56 ms")

        if not self.packets:
            return

        title, word = self.packets[self.scope_index]
        self.scope_info.config(text=f"Packet {self.scope_index + 1}/{len(self.packets)}: {title}  |  Bit 1 (LSB) -> Bit 32 (MSB)")

        x_start = 74
        bit_w = 24
        half_w = 12
        y_a = 52
        y_b = 124
        amp = 21

        # Sol eksen voltaj yazilari
        self.canvas.create_text(8, y_a - amp, text="+5V High", anchor="w", fill="#9aa5b1", font=("Consolas", 7))
        self.canvas.create_text(8, y_a, text="A (0V)", anchor="w", fill="#4fc3f7", font=("Consolas", 8, "bold"))
        self.canvas.create_text(8, y_a + amp, text="-5V Low", anchor="w", fill="#9aa5b1", font=("Consolas", 7))

        self.canvas.create_text(8, y_b - amp, text="+5V High", anchor="w", fill="#9aa5b1", font=("Consolas", 7))
        self.canvas.create_text(8, y_b, text="B (0V)", anchor="w", fill="#ff7043", font=("Consolas", 8, "bold"))
        self.canvas.create_text(8, y_b + amp, text="-5V Low", anchor="w", fill="#9aa5b1", font=("Consolas", 7))

        self.canvas.create_line(x_start, y_a, x_start + 32 * bit_w, y_a, fill="#323842")
        self.canvas.create_line(x_start, y_b, x_start + 32 * bit_w, y_b, fill="#323842")

        pts_a = [x_start, y_a]
        pts_b = [x_start, y_b]

        for i in range(32):
            x0 = x_start + i * bit_w
            xm = x0 + half_w
            x1 = x0 + bit_w
            bit = (word >> i) & 1

            self.canvas.create_line(x0, 18, x0, 155, fill="#2c323b", dash=(2, 2))
            self.canvas.create_text(xm, 10, text=str(i + 1), fill="#cbd2d9", font=("Consolas", 7))

            b_col = "#81c784" if bit == 1 else "#ffd54f"
            self.canvas.create_text(xm, 164, text=str(bit), fill=b_col, font=("Consolas", 8, "bold"))

            # Bipolar Return-to-Zero: Lojik 1 -> A=+5V, B=-5V | Lojik 0 -> A=-5V, B=+5V
            ya = (y_a - amp) if bit == 1 else (y_a + amp)
            yb = (y_b + amp) if bit == 1 else (y_b - amp)

            pts_a.extend([x0, y_a, x0, ya, xm, ya, xm, y_a, x1, y_a])
            pts_b.extend([x0, y_b, x0, yb, xm, yb, xm, y_b, x1, y_b])

        self.canvas.create_line(x_start + 32 * bit_w, 18, x_start + 32 * bit_w, 155, fill="#2c323b", dash=(2, 2))
        self.canvas.create_line(*pts_a, fill="#4fc3f7", width=2)
        self.canvas.create_line(*pts_b, fill="#ff7043", width=2)

    def on_scope_hover(self, event):
        if not self.packets:
            return
        x_start = 74
        bit_w = 24
        idx = (event.x - x_start) // bit_w
        if 0 <= idx < 32:
            _, word = self.packets[self.scope_index]
            bit = (word >> idx) & 1
            if bit == 1:
                self.volt_lbl.config(text=f"Bit {idx + 1} (Logic 1): Va=+5V, Vb=-5V -> Voltmeter: +10V", fg="#1b5e20")
            else:
                self.volt_lbl.config(text=f"Bit {idx + 1} (Logic 0): Va=-5V, Vb=+5V -> Voltmeter: -10V", fg="#b71c1c")

    def do_decode(self):
        raw_input = self.dec_entry.get().strip()
        if not raw_input:
            return

        sdi_map = {0: "All Systems", 1: "System 1 (Captain)", 2: "System 2 (First Officer)", 3: "System 3 (Backup)"}
        ssm_map = {0: "SENSOR FAULT!", 1: "Data Not Ready", 2: "Test Mode", 3: "Healthy / Normal"}

        try:
            parts = raw_input.split()
            lines = []
            full_word = []
            scope_list = []

            for idx, item in enumerate(parts, 1):
                word = int(item, 2) if (set(item) <= {"0", "1"} and len(item) == 32) else int(item, 16)
                if not (0 <= word <= 0xFFFFFFFF):
                    raise ValueError(f"Gecersiz 32-bit paket: {item}")

                scope_list.append((f"Decoded #{idx} ({item})", word))

                # Saga kaydirma (>>) ve maskeleme (&) ile paket icindeki alanlari okuma
                raw_lbl = word & 0xFF
                lbl_val = reverse_8bits(raw_lbl) if self.rev_label.get() else raw_lbl
                lbl_oct = f"{lbl_val:03o}"

                sdi = (word >> 8) & 0x03
                data_u = (word >> 10) & 0x7FFFF
                data_s = data_u - (1 << 19) if (data_u & (1 << 18)) else data_u
                ssm = (word >> 29) & 0x03

                parity_ok = (bin(word).count("1") % 2 == 1)
                lbl_name, unit = LABELS.get(lbl_oct, ("Custom Data", ""))

                lines.append(f"--- Packet #{idx} ({item}) ---")

                if not parity_ok:
                    lines.append("Cable Check (Parity) : CORRUPTED! (Parity Error)")
                    if not self.read_dropped.get():
                        lines.append("Receiver Action      : PACKET DROPPED! (Rejected for flight safety)")
                        lines.append("")
                        continue
                else:
                    lines.append("Cable Check (Parity) : OK (Valid Odd Parity)")

                lines.append(f"Data Type (Label)    : {lbl_oct} ({lbl_name})")
                lines.append(f"Sensor Health (SSM)  : {ssm_map[ssm]}")

                chars = "".join(
                    chr((word >> shift) & 0x7F)
                    for shift in (8, 15, 22)
                    if 32 <= ((word >> shift) & 0x7F) <= 126
                )

                if lbl_oct == "356" or (lbl_oct == "350" and chars and not (0 <= data_s <= 9999)):
                    full_word.append(chars)
                    lines.append(f"Text Part            : '{chars}'")
                elif lbl_oct == "350":
                    lines.append(f"From System (SDI)    : {sdi_map[sdi]}")
                    lines.append(f"Fault Code           : {data_s}")
                else:
                    unit_txt = f" {unit}" if unit else ""
                    lines.append(f"From System (SDI)    : {sdi_map[sdi]}")
                    lines.append(f"Value                : {data_s}{unit_txt}")
                lines.append("")

            if full_word:
                lines.append(f">>> Full Decoded Word: '{''.join(full_word)}'")

            if scope_list:
                self.packets = scope_list
                self.scope_index = 0
                self.draw_waveform()

            self.write_box(self.dec_box, "\n".join(lines))
        except Exception as err:
            messagebox.showerror("Cozumleme Hatasi", str(err))

    def clear_all(self):
        self.dec_entry.delete(0, tk.END)
        self.write_box(self.dec_box, "")

    def write_box(self, widget, text):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert("1.0", text)
        widget.config(state="disabled")


if __name__ == "__main__":
    win = tk.Tk()
    Arinc429BenchTool(win)
    win.mainloop()
