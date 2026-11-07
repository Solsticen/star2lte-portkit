"""Windows UI for the pinned PortKit universal ROM. No action starts on launch."""
from pathlib import Path
import argparse
import dataclasses
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import portkit_installer_core as core


class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PortKit Installer • Galaxy S9+ F/N')
        self.geometry(f'1040x{min(820, self.winfo_screenheight()-90)}')
        self.minsize(900, 650)
        self.configure(bg='#eef2f7')
        self.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('.', font=('Segoe UI', 10))
        style.configure('TFrame', background='#eef2f7')
        style.configure('TLabel', background='#eef2f7')
        style.configure('Title.TLabel', font=('Segoe UI', 22, 'bold'), foreground='#172b4d')
        style.configure('Muted.TLabel', foreground='#53637b')
        style.configure('TButton', padding=(12, 7))
        style.configure('Install.TButton', foreground='white', background='#175cd3', font=('Segoe UI', 11, 'bold'))
        style.map('Install.TButton', background=[('disabled', '#a7b7cd'), ('active', '#124cad')])
        style.configure('Treeview', rowheight=32, background='white', fieldbackground='white')
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))
        self.rom = tk.StringVar()
        self.mode = tk.StringVar(value='portkit')
        default_rom = core.app_dir() / core.engine.ZIP_NAME
        if default_rom.exists():
            self.rom.set(str(default_rom))
        self.adb = tk.StringVar(value=str(core.app_dir() / 'adb' / 'adb.exe'))
        self.allow_layout = tk.BooleanVar(value=False)
        self.phase = tk.StringVar(value='Chọn ZIP ROM, quét và chọn máy, rồi bấm Cài ROM.')
        self.elapsed = tk.StringVar(value='')
        self.phones = []
        self.selected = set()
        self.events = queue.Queue()
        self.busy = False
        self.action = None
        self.started = 0
        self.logs = None
        self.controls = []
        self.build_ui()
        self.after(100, self.poll)

    def button(self, parent, text, command, **kwargs):
        b = ttk.Button(parent, text=text, command=command, **kwargs)
        self.controls.append(b)
        return b

    def build_ui(self):
        frame = ttk.Frame(self, padding=22)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(11, weight=1)
        ttk.Label(frame, text='PortKit Installer', style='Title.TLabel').grid(row=0, column=0, columnspan=3, sticky='w')
        ttk.Label(frame, text='Android 16 / One UI 8  •  Galaxy S9+ SM-G965F / SM-G965N', style='Muted.TLabel').grid(row=1, column=0, columnspan=3, sticky='w', pady=(3, 15))

        ttk.Label(frame, text='1. Chế độ ROM').grid(row=2, column=0, sticky='w', padx=(0, 12))
        mode_row = ttk.Frame(frame)
        mode_row.grid(row=2, column=1, columnspan=2, sticky='w', pady=(0, 6))
        mode_portkit = ttk.Radiobutton(mode_row, text='PortKit đã xác thực hash', value='portkit', variable=self.mode,
                                       command=self.mode_changed)
        mode_portkit.pack(side='left'); self.controls.append(mode_portkit)
        mode_external = ttk.Radiobutton(mode_row, text='ZIP recovery ngoài', value='external', variable=self.mode,
                                        command=self.mode_changed)
        mode_external.pack(side='left', padx=(16, 0)); self.controls.append(mode_external)
        self.rom_label = ttk.Label(frame, text='2. ZIP ROM')
        self.rom_label.grid(row=3, column=0, sticky='w', padx=(0, 12))
        entry = ttk.Entry(frame, textvariable=self.rom)
        entry.grid(row=3, column=1, sticky='ew', padx=(0, 8)); self.controls.append(entry)
        self.button(frame, 'Chọn file…', self.pick_rom).grid(row=3, column=2, sticky='ew')
        self.rom_hint = ttk.Label(frame, text='Dùng ZIP universal PortKit đã tải đủ; không chọn cleaner.zip hoặc repartitioner.zip.', style='Muted.TLabel')
        self.rom_hint.grid(row=4, column=1, columnspan=2, sticky='w', pady=(4, 10))

        row = ttk.Frame(frame)
        row.grid(row=5, column=0, columnspan=3, sticky='ew', pady=(0, 6))
        ttk.Label(row, text='2. Chọn máy', font=('Segoe UI', 11, 'bold')).pack(side='left')
        self.button(row, 'Quét máy', self.refresh).pack(side='right')
        self.button(row, 'Chọn ADB…', self.pick_adb).pack(side='right', padx=8)
        self.button(row, 'Kiểm file ROM', lambda: self.start('package')).pack(side='right')

        cols = ('pick', 'serial', 'model', 'state', 'result')
        self.tree = ttk.Treeview(frame, columns=cols, show='headings', selectmode='none', height=4)
        for key, title, width in zip(cols, ('Chọn', 'Serial', 'Model thật', 'Kết nối', 'Kết quả / bước hiện tại'), (55, 170, 110, 105, 380)):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=width if key != 'result' else 200, stretch=key == 'result')
        self.tree.grid(row=6, column=0, columnspan=3, sticky='ew')
        self.tree.bind('<Button-1>', self.toggle_row)
        ttk.Label(frame, text='Bấm vào dòng để chọn/bỏ chọn. Máy Android sẽ được đưa về TWRP khi cài.', style='Muted.TLabel').grid(row=7, column=0, columnspan=3, sticky='w', pady=(5, 9))

        options = ttk.Frame(frame)
        options.grid(row=8, column=0, columnspan=3, sticky='ew')
        self.layout_check = ttk.Checkbutton(options, text='Chuẩn bị layout PortKit nếu thiếu (repartition + xóa dữ liệu)', variable=self.allow_layout)
        self.layout_check.pack(side='left'); self.controls.append(self.layout_check)
        self.legacy_button = self.button(options, 'Cleaner / repartitioner?', self.legacy_info)
        self.legacy_button.pack(side='right')
        self.layout_hint = ttk.Label(frame, text='Mặc định giữ layout hiện có. Nhánh ghi GPT trên layout stock chưa được kiểm thực tế.', style='Muted.TLabel')
        self.layout_hint.grid(row=9, column=0, columnspan=3, sticky='w', pady=(4, 10))

        actions = ttk.Frame(frame)
        actions.grid(row=10, column=0, columnspan=3, sticky='ew', pady=(0, 10))
        self.button(actions, 'Cài ROM • xóa dữ liệu', lambda: self.start('flash'), style='Install.TButton').pack(side='left')
        self.button(actions, 'Kiểm boot', lambda: self.start('check-boot')).pack(side='left', padx=8)
        self.button(actions, 'Kiểm sau reboot', lambda: self.start('verify-reboot')).pack(side='left')
        ttk.Button(actions, text='Mở log', command=self.open_logs).pack(side='right')

        log_frame = ttk.Frame(frame)
        log_frame.grid(row=11, column=0, columnspan=3, sticky='nsew')
        self.log = tk.Text(log_frame, height=8, wrap='word', bg='#172b4d', fg='#e8eff9', font=('Consolas', 10), relief='flat', padx=10, pady=8, state='disabled')
        self.log.pack(side='left', fill='both', expand=True)
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        scroll.pack(side='right', fill='y'); self.log.configure(yscrollcommand=scroll.set)
        ttk.Label(frame, textvariable=self.phase).grid(row=12, column=0, columnspan=3, sticky='w', pady=(10, 4))
        self.progress = ttk.Progressbar(frame, mode='indeterminate')
        self.progress.grid(row=13, column=0, columnspan=2, sticky='ew')
        ttk.Label(frame, textvariable=self.elapsed).grid(row=13, column=2, sticky='e')
        ttk.Label(frame, text='ZIP recovery ngoài không được xác thực nhà phát hành. Kiểm kỹ model, hash và log; dừng batch khi có lỗi.', style='Muted.TLabel').grid(row=14, column=0, columnspan=3, sticky='w', pady=(10, 0))
        self.mode_changed()

    def mode_changed(self):
        external = self.mode.get() == 'external'
        if external:
            self.rom_hint.configure(text='ZIP recovery ngoài: tool kiểm model, truyền 8 phần và xác minh hash. Hash chỉ nhận dạng file, không xác thực tác giả ROM.')
            self.layout_hint.configure(text='ROM format/repartition DATA cần microSD/USB-OTG exFAT hoặc ext4, khoảng 7 GB trống. UN1CA G965F đúng hash được preflight layout chỉ đọc trước khi cho staging nội bộ.')
            self.layout_check.configure(state='disabled')
            self.legacy_button.configure(state='disabled')
        else:
            self.rom_hint.configure(text='Dùng ZIP universal PortKit đã tải đủ; không chọn cleaner.zip hoặc repartitioner.zip.')
            self.layout_hint.configure(text='Mặc định giữ layout hiện có. Nhánh ghi GPT trên layout stock chưa được kiểm thực tế.')
            self.layout_check.configure(state='normal')
            self.legacy_button.configure(state='normal')

    def append_log(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', time.strftime('%H:%M:%S') + '  ' + text + '\n')
        self.log.see('end'); self.log.configure(state='disabled')

    def pick_rom(self):
        title = 'Chọn ZIP recovery ngoài' if self.mode.get() == 'external' else 'Chọn ZIP ROM universal PortKit'
        p = filedialog.askopenfilename(title=title, filetypes=[('ROM ZIP', '*.zip')])
        if p: self.rom.set(p)

    def pick_adb(self):
        p = filedialog.askopenfilename(title='Chọn adb.exe (đã kiểm với 35.0.2)', filetypes=[('ADB', 'adb.exe'), ('EXE', '*.exe')])
        if p: self.adb.set(p)

    def toggle_row(self, event):
        if self.busy: return 'break'
        serial = self.tree.identify_row(event.y)
        phone = next((p for p in self.phones if p.serial == serial), None)
        if phone and phone.eligible:
            if serial in self.selected: self.selected.remove(serial)
            else: self.selected.add(serial)
            values = list(self.tree.item(serial, 'values')); values[0] = '☑' if serial in self.selected else '☐'
            self.tree.item(serial, values=values)
        return 'break'

    def set_busy(self, busy, action=None):
        self.busy, self.action = busy, action
        for control in self.controls:
            control.configure(state='disabled' if busy else 'normal')
        if not busy:
            self.mode_changed()
        if busy:
            self.started = time.monotonic(); self.progress.start(12)
        else: self.progress.stop()

    def refresh(self):
        if self.busy: return
        self.set_busy(True, 'scan'); self.phase.set('Đang đọc các máy ADB — không wipe hoặc reboot.')
        adb = self.adb.get()
        def worker():
            try: self.events.put(('phones', '', core.scan(adb)))
            except Exception as exc: self.events.put(('error', '', str(exc)))
            finally: self.events.put(('done', '', None))
        threading.Thread(target=worker, daemon=True).start()

    def start(self, action):
        if self.busy: return
        selected = tuple(p.serial for p in self.phones if p.serial in self.selected)
        try:
            if not Path(self.rom.get()).is_file(): raise ValueError('Chọn ZIP ROM trước.')
            if action != 'package':
                allowed = core.EXTERNAL_SUPPORTED_MODELS if self.mode.get() == 'external' else None
                core.validate_selection(self.phones, selected, allowed_models=allowed)
            if self.mode.get() == 'external' and action not in ('package', 'flash'):
                raise ValueError('Chế độ ROM ngoài chỉ hỗ trợ kiểm ZIP hoặc cài recovery ZIP.')
            if action != 'package' and not Path(self.adb.get()).is_file(): raise ValueError('Không tìm thấy adb.exe.')
        except ValueError as exc:
            messagebox.showerror('Chưa sẵn sàng', str(exc), parent=self); return
        allow = self.allow_layout.get() if action == 'flash' else False
        if action == 'flash':
            detail = '\n'.join(f'• {p.model} — {p.serial}' for p in self.phones if p.serial in selected)
            if self.mode.get() == 'external':
                note = ('\n\nROM ngoài không được PortKit xác thực. Updater có thể repartition và xóa USERDATA/CACHE/OMR/HIDDEN. '
                        'Không có backup tự động. Tool sẽ chuyển ZIP thành 8 phần, ghép và kiểm SHA-256 trước khi chạy updater. '
                        'Với ROM format DATA, gắn microSD/USB-OTG exFAT/ext4 có ít nhất 7 GB trống trong TWRP; không dùng FAT32.')
                if not messagebox.askyesno('Xác nhận cài ROM ngoài',
                        f'ROM: {Path(self.rom.get()).name}\nMáy mục tiêu:\n{detail}{note}\n\nChỉ tiếp tục nếu đã tin nguồn ROM và chấp nhận toàn bộ lệnh trong updater-script.', parent=self, default='no'):
                    return
                phrase = simpledialog.askstring('Xác nhận lần cuối',
                    'Gõ FLASH EXTERNAL để xác nhận rằng updater của ROM ngoài có thể repartition và xóa dữ liệu.', parent=self)
                if phrase != 'FLASH EXTERNAL':
                    return
            else:
                note = '\nCó cho phép đổi partition layout nếu thiếu. Nhánh stock chưa kiểm thực tế.' if allow else '\nGiữ layout; nếu thiếu, tool dừng trước format.'
                if not messagebox.askyesno('Xác nhận cài fresh',
                        f'XÓA toàn bộ ứng dụng, tài khoản và file trong bộ nhớ trong của:\n{detail}\n\nROM: {Path(self.rom.get()).name}\n{note}\n\nTiếp tục cài?', parent=self, default='no'):
                    return
        if action == 'verify-reboot':
            if not messagebox.askyesno('Kiểm persistence', 'Hoàn tất Setup Wizard và mở khóa các máy đã chọn trước. Phép kiểm có reboot, không wipe. Tiếp tục?', parent=self, default='no'):
                return
        try: logs = core.new_log_dir()
        except OSError as exc:
            messagebox.showerror('Không tạo được log', str(exc), parent=self); return
        self.logs = logs
        self.set_busy(True, action)
        self.phase.set('Bắt đầu kiểm ROM')
        self.append_log(f'Log lần chạy: {logs}')
        rom, adb = self.rom.get(), self.adb.get()
        def emit(kind, serial, value): self.events.put((kind, serial, value))
        def worker():
            try:
                results = core.operate(rom, adb, selected, action, allow, logs, emit,
                                       confirmed=action == 'flash', mode=self.mode.get())
                emit('finished', '', results)
            except Exception as exc:
                (logs / 'gui-error.txt').write_text(str(exc), encoding='utf-8')
                emit('error', '', str(exc))
            finally: emit('done', '', None)
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        while True:
            try: kind, serial, value = self.events.get_nowait()
            except queue.Empty: break
            if kind == 'phones':
                self.phones = value
                self.selected.intersection_update(p.serial for p in value if p.eligible)
                self.tree.delete(*self.tree.get_children())
                for p in value:
                    state = {'device':'Android', 'recovery':'TWRP', 'unauthorized':'Chưa Allow'}.get(p.state, p.state)
                    self.tree.insert('', 'end', iid=p.serial, values=('☑' if p.serial in self.selected else '☐', p.serial, p.model or '—', state, p.error or 'Sẵn sàng chọn'))
                self.phase.set(f'Có {len(value)} máy; bấm vào dòng để chọn.')
            elif kind in ('log', 'phase'):
                if kind == 'phase':
                    self.phase.set((serial + ': ' if serial else '') + value)
                    if serial and self.tree.exists(serial):
                        values = list(self.tree.item(serial, 'values')); values[-1] = value; self.tree.item(serial, values=values)
                self.append_log((serial + '  ' if serial else '') + value)
            elif kind == 'result':
                status = core.STATUS_TEXT.get(value['status'], value['status'])
                geometry = value.get('geometry', {})
                if geometry.get('LAYOUT_READY') == '0': status += ' — layout thiếu'
                if self.tree.exists(serial):
                    values = list(self.tree.item(serial, 'values')); values[-1] = status; self.tree.item(serial, values=values)
                self.append_log(serial + '  ' + status + (' | ' + value['error'] if 'error' in value else ''))
            elif kind == 'error':
                self.phase.set('Đã dừng — xem lỗi và log; không tự flash lại.')
                self.append_log('LỖI: ' + value)
                messagebox.showerror('Thao tác đã dừng', value + '\n\nGiữ log để chẩn đoán. Không tự chạy lại flash khi chưa biết phase.', parent=self)
            elif kind == 'finished':
                failed = any(r['status'] == 'FAILED' for r in value)
                self.phase.set('Có máy lỗi — batch đã dừng.' if failed else 'Hoàn tất thao tác. Xem kết quả từng máy và thư mục log.')
                if self.action == 'flash' and any(r['status'] == 'SETUP_REQUIRED' for r in value):
                    self.append_log('Hoàn tất Setup Wizard trên máy, sau đó chọn Kiểm sau reboot.')
            elif kind == 'done': self.set_busy(False)
        if self.busy:
            secs = int(time.monotonic() - self.started)
            self.elapsed.set(f'{secs//60:02d}:{secs%60:02d}')
        self.after(100, self.poll)

    def legacy_info(self):
        messagebox.showinfo('Không dùng hai ZIP Duhan với ROM này',
            'repartitioner.zip đã kiểm: SYSTEM 6.700 MiB / VENDOR 725 MiB. PortKit cần layout 9.500 / 1.300 MiB.\n\ncleaner.zip format OS + dữ liệu, không làm partition lớn hơn.\n\nKhông cần hai ZIP đó. Nếu layout đã đúng, cài thẳng. Nếu thiếu, dùng nhánh layout PortKit có kiểm geometry; nhánh ghi GPT stock còn chưa qualification.', parent=self)

    def open_logs(self):
        p = self.logs or core.log_base(); p.mkdir(parents=True, exist_ok=True)
        os.startfile(str(p))

    def close(self):
        if self.busy:
            messagebox.showinfo('Đang chạy', 'Giữ tool mở cho tới khi thao tác hoàn tất. Không ngắt tiến trình đang ghi partition.', parent=self)
            return
        self.destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scan-report', type=Path, help='Readonly packaged-EXE smoke test; no GUI, wipe, reboot or flash')
    parser.add_argument('--ui-report', type=Path, help='Tk runtime/layout and readonly scan smoke test; closes automatically')
    args = parser.parse_args()
    if args.scan_report:
        try:
            phones = core.scan(core.app_dir() / 'adb' / 'adb.exe')
            report = {'mode':'READ_ONLY_SCAN', 'phones':[dataclasses.asdict(p) for p in phones]}
        except Exception as exc: report = {'mode':'READ_ONLY_SCAN', 'error':str(exc)}
        args.scan_report.write_text(json.dumps(report, indent=2), encoding='utf-8')
        return
    if args.ui_report:
        root = Installer()
        root.update_idletasks()
        root.refresh()
        started = time.monotonic()
        def complete():
            if root.busy and time.monotonic()-started < 45:
                root.after(100, complete); return
            bounds = [root.winfo_width(), root.winfo_height()]
            rects = [{'type':w.winfo_class(), 'text':str(w.cget('text')) if 'text' in w.keys() else '',
                      'x':w.winfo_rootx()-root.winfo_rootx(), 'y':w.winfo_rooty()-root.winfo_rooty(),
                      'width':w.winfo_width(), 'height':w.winfo_height()} for w in root.controls]
            report = {'mode':'TK_UI_READ_ONLY_SCAN', 'tk_version':root.tk.call('info','patchlevel'),
                      'completed':not root.busy,'window':bounds,'controls':rects,
                      'controls_inside_window':all(r['width']>1 and r['height']>1 and r['x']>=0 and r['y']>=0
                        and r['x']+r['width']<=bounds[0] and r['y']+r['height']<=bounds[1] for r in rects),
                      'phones':[dataclasses.asdict(p) for p in root.phones], 'selected':list(root.selected),
                      'repartition_default':root.allow_layout.get(), 'no_flash_or_reboot':True}
            args.ui_report.write_text(json.dumps(report,indent=2),encoding='utf-8')
            root.destroy()
        root.after(200,complete)
        root.mainloop()
        return
    Installer().mainloop()


if __name__ == '__main__':
    main()
