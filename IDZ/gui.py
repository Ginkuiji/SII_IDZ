import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from engine import *
from parser import load_kb, parse_atom, parse_query, parse_fact_line, parse_rule_line
from logic import Var


class ExpertSystemGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Экспертная система (Логика предикатов)")
        self.root.geometry("900x600")

        self.kb = None
        self.kb_path = None

        # =====================================================
        #                     МЕНЮ
        # =====================================================
        menubar = tk.Menu(root)
        root.config(menu=menubar)

        # --- Файл ---
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)

        file_menu.add_command(
            label="Загрузить базу знаний",
            command=self.load_kb
        )
        file_menu.add_command(
            label="Сохранить базу знаний",
            command=self.save_kb
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Выход",
            command=root.quit
        )

        # --- Экспертные функции ---
        expert_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Экспертные функции", menu=expert_menu)

        expert_menu.add_command(
            label="Добавить DOMAIN",
            command=self.add_domain
        )
        expert_menu.add_command(
            label="Добавить FACT",
            command=self.add_fact
        )
        expert_menu.add_command(
            label="Добавить RULE",
            command=self.add_rule
        )
        expert_menu.add_separator()
        expert_menu.add_command(
            label="Конструктор запросов",
            command=self.open_query_builder
        )

        # --- Справка ---
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Справка", menu=help_menu)

        help_menu.add_command(
            label="О программе",
            command=lambda: messagebox.showinfo(
                "О программе",
                "Экспертная система\n"
                "Логика предикатов\n\n"
                "Поддержка:\n"
                "• переменных\n"
                "• EXISTS / FORALL\n"
                "• NOT (negation as failure)\n"
                "• WHY (объяснение вывода)"
            )
        )

        # =====================================================
        #                ПАНЕЛЬ ЗАПРОСА
        # =====================================================
        query_frame = tk.LabelFrame(root, text="Запрос", padx=10, pady=10)
        query_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(query_frame, text="Введите запрос:").grid(row=0, column=0, sticky="w")

        self.query_entry = tk.Entry(query_frame, width=60)
        self.query_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.query_entry.insert(0, "Например: Parent(alice, X)")

        run_btn = tk.Button(
            query_frame,
            text="Выполнить запрос",
            width=20,
            command=self.query
        )
        run_btn.grid(row=0, column=2, padx=10)

        # Enter = выполнить запрос
        self.root.bind("<Return>", lambda e: self.query())

        # =====================================================
        #                ПАНЕЛЬ РЕЗУЛЬТАТОВ
        # =====================================================
        result_frame = tk.LabelFrame(root, text="Результаты", padx=10, pady=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)

        scrollbar = tk.Scrollbar(result_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.output = tk.Text(
            result_frame,
            height=20,
            yscrollcommand=scrollbar.set,
            font=("Consolas", 10)
        )
        self.output.pack(fill="both", expand=True)
        self.output.tag_config("ok", foreground="green")
        self.output.tag_config("fail", foreground="red")
        self.output.tag_config("title", font=("Segoe UI", 10, "bold"))


        scrollbar.config(command=self.output.yview)

        # =====================================================
        #                ПОДСКАЗКА
        # =====================================================
        self.output.insert(
            tk.END,
            "Примеры запросов:\n"
            "  Human(alice)\n"
            "  Parent(alice, X)\n"
            "  EXISTS X Parent(alice, X)\n"
            "  FORALL X Mortal(X)\n"
            "  NOT Mortal(alice)\n"
            "  WHY GrandParent(alice, carol)\n\n"
        )

        self.query_entry.focus()


    def save_kb(self):
        if not self.kb or not self.kb_path:
            messagebox.showwarning("Внимание", "База знаний не загружена")
            return

        try:
            save_kb_to_file(self.kb, self.kb_path)
            messagebox.showinfo("Готово", "База знаний сохранена")
            self.output.insert(tk.END, "База знаний сохранена в файл\n")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    # ---------- Загрузка БЗ ----------
    def load_kb(self):
        path = filedialog.askopenfilename(
            filetypes=[("Knowledge Base", "*.kb"), ("All files", "*.*")]
        )
        if not path:
            return

        try:
            domain, facts, rules = load_kb(path)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки БЗ:\n{e}")
            return

        self.kb = KnowledgeBase(domain)

        for f in facts:
            self.kb.add_fact(f)
        for r in rules:
            self.kb.add_rule(r)

        forward_chain(self.kb)
        self.kb_path = path

        messagebox.showinfo("Готово", "База знаний загружена и обработана")
        self.output.insert(tk.END, f"\nЗагружено фактов: {len(self.kb.facts)}\n")

    # ---------- Выполнение запроса ----------
    def query(self):
        if not self.kb:
            messagebox.showwarning("Внимание", "Сначала загрузите базу знаний")
            return

        text = self.query_entry.get().strip()
        if not text:
            return

        self.output.insert(tk.END, f"\n> {text}\n")

        # ---------- WHY ----------
        if text.upper().startswith("WHY"):
            try:
                atom = parse_atom(text[3:].strip())

                has_vars = any(isinstance(a, Var) for a in atom.args)

                if has_vars:
                    from engine import explain_with_vars
                    explanation = explain_with_vars(self.kb, atom)
                else:
                    if atom in self.kb.facts:
                        explanation = explain(self.kb, atom)
                    else:
                        explanation = explain_why_not(self.kb, atom)    

                self.output.insert(tk.END, explanation + "\n")

            except Exception as e:
                self.output.insert(tk.END, f"Ошибка: {e}\n")
            return


        try:
            qtype, *data = parse_query(text)
        except Exception as e:
            self.output.insert(tk.END, f"Ошибка запроса: {e}\n")
            return
        
        if qtype == "NOT":
            atom = data[0]
            result = query_not(self.kb, atom)
            self.output.insert(tk.END, f"NOT {atom} → {result}\n")
            return

        elif qtype == "EXISTS":
            var, atom = data  # atom: Atom
            result = query_exists(self.kb, var, atom)
            self.output.insert(tk.END, f"∃{var} {atom} → {result}\n")
            return

        elif qtype == "FORALL":
            var, atom = data  # atom: Atom
            result = query_forall(self.kb, var, atom)
            self.output.insert(tk.END, f"∀{var} {atom} → {result}\n")
            return

        elif qtype == "ATOM":
            atom = data[0]    # atom: Atom (теперь это очевидно и для Pylance)

        elif qtype == "FORALL_IF":
            var, cond, cons = data
            result = query_forall_if(self.kb, var, cond, cons)
            self.output.insert(tk.END, f"∀{var} ({cond} → {cons}) → {result}\n")
            return

        elif qtype == "EXISTS_AND":
            var, parts = data
            result = query_exists_and(self.kb, var, parts)
            self.output.insert(tk.END, f"∃{var} ({' & '.join(map(str, parts))}) → {result}\n")
            return


        else:
            self.output.insert(tk.END, "Неизвестный тип запроса\n")
            return


        # Есть ли переменные?
        has_vars = any(isinstance(a, Var) for a in atom.args)

        if has_vars:
            solutions = query_with_vars(self.kb, atom)
            if not solutions:
                self.output.insert(tk.END, "Решений нет\n")
            else:
                for s in solutions:
                    self.output.insert(tk.END, f"{s}\n")
        else:
            result = atom in self.kb.facts
            self.output.insert(tk.END, f"{atom} → {result}\n")

    # ---------- Подсказка ----------
    def print_help(self):
        self.output.insert(
            tk.END,
            "Примеры запросов:\n"
            "  Human(alice)\n"
            "  Parent(alice, X)\n"
            "  EXISTS X Parent(alice, X)\n"
            "  FORALL X Mortal(X)\n"
            "  WHY GrandParent(alice, carol)\n\n"
            "  NOT Mortal(alice)\n"
        )

    def add_domain(self):
        if not self.kb:
            messagebox.showwarning("Внимание", "Сначала загрузите базу знаний")
            return

        value = simpledialog.askstring(
            "Добавить DOMAIN",
            "Введите элементы DOMAIN через запятую:"
        )
        if not value:
            return

        items = [x.strip() for x in value.split(",")]
        self.kb.add_domain(items)

        self.output.insert(tk.END, f"DOMAIN обновлён: {items}\n")

    def add_fact(self):
        if not self.kb:
            messagebox.showwarning("Внимание", "Сначала загрузите базу знаний")
            return

        value = simpledialog.askstring(
            "Добавить FACT",
            "Введите факт (например: Human(dave)):"
        )
        if not value:
            return

        try:
            fact = parse_fact_line(value)
            self.kb.add_fact(fact)
            forward_chain(self.kb)
            self.output.insert(tk.END, f"Факт добавлен: {fact}\n")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def add_rule(self):
        if not self.kb:
            messagebox.showwarning("Внимание", "Сначала загрузите базу знаний")
            return

        value = simpledialog.askstring(
            "Добавить RULE",
            "Введите правило (например: Mortal(X) :- Human(X)):"
        )
        if not value:
            return

        try:
            rule = parse_rule_line(value)
            self.kb.add_rule(rule)
            forward_chain(self.kb)
            self.output.insert(tk.END, f"Правило добавлено: {rule}\n")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def open_query_builder(self):
        if not self.kb:
            messagebox.showwarning("Внимание", "Сначала загрузите базу знаний")
            return

        win = tk.Toplevel(self.root)
        win.title("Конструктор запросов")
        win.grab_set()

        # =====================================================
        #                    КВАНТОР
        # =====================================================
        tk.Label(win, text="Квантор:").grid(row=0, column=0, sticky="w", padx=5, pady=5)

        quant = tk.StringVar(value="NONE")
        tk.OptionMenu(
            win, quant,
            "NONE", "EXISTS", "FORALL", "WHY", "NOT"
        ).grid(row=0, column=1, sticky="w", padx=5)

        # =====================================================
        #                  ОГРАНИЧЕНИЕ
        # =====================================================
        tk.Label(win, text="Связка:").grid(row=1, column=0, sticky="w", padx=5)

        constraint = tk.StringVar(value="NONE")
        constraint_box = tk.OptionMenu(win, constraint, "NONE")
        constraint_box.grid(row=1, column=1, sticky="w", padx=5)

        def update_constraints(*_):
            menu = constraint_box["menu"]
            menu.delete(0, "end")

            q = quant.get()
            if q == "EXISTS":
                options = ["NONE", "AND"]
            elif q == "FORALL":
                options = ["NONE", "IMPLIES"]
            else:
                options = ["NONE"]

            for opt in options:
                menu.add_command(label=opt, command=lambda v=opt: constraint.set(v))

            constraint.set("NONE")

        quant.trace_add("write", update_constraints)
        update_constraints()

        # =====================================================
        #                ПРЕДИКАТ A
        # =====================================================
        predicates = sorted(
            {f.pred for f in self.kb.facts} |
            {r.head.pred for r in self.kb.rules}
        )

        tk.Label(win, text="Предикат A:").grid(row=2, column=0, sticky="w", padx=5)

        pred_a = tk.StringVar(value=predicates[0] if predicates else "")
        tk.OptionMenu(win, pred_a, *predicates).grid(
            row=2, column=1, sticky="w", padx=5
        )

        tk.Label(win, text="Аргументы A:").grid(row=3, column=0, sticky="nw", padx=5)

        args_frame_a = tk.Frame(win)
        args_frame_a.grid(row=3, column=1, sticky="w")

        args_a = []

        def add_arg_a():
            row = len(args_a)
            val = tk.StringVar()
            is_var = tk.BooleanVar()

            tk.Entry(args_frame_a, textvariable=val, width=10).grid(row=row, column=0)
            tk.Checkbutton(
                args_frame_a, text="X", variable=is_var
            ).grid(row=row, column=1)

            args_a.append((val, is_var))

        tk.Button(win, text="Добавить аргумент A", command=add_arg_a).grid(
            row=4, column=1, sticky="w", padx=5, pady=3
        )

        # =====================================================
        #                ПРЕДИКАТ B
        # =====================================================
        tk.Label(win, text="Предикат B:").grid(row=5, column=0, sticky="w", padx=5)

        pred_b = tk.StringVar(value=predicates[0] if predicates else "")
        pred_b_menu = tk.OptionMenu(win, pred_b, *predicates)
        pred_b_menu.grid(row=5, column=1, sticky="w", padx=5)

        tk.Label(win, text="Аргументы B:").grid(row=6, column=0, sticky="nw", padx=5)

        args_frame_b = tk.Frame(win)
        args_frame_b.grid(row=6, column=1, sticky="w")

        args_b = []

        def add_arg_b():
            row = len(args_b)
            val = tk.StringVar()
            is_var = tk.BooleanVar()

            tk.Entry(args_frame_b, textvariable=val, width=10).grid(row=row, column=0)
            tk.Checkbutton(
                args_frame_b, text="X", variable=is_var
            ).grid(row=row, column=1)

            args_b.append((val, is_var))

        tk.Button(win, text="Добавить аргумент B", command=add_arg_b).grid(
            row=7, column=1, sticky="w", padx=5, pady=3
        )

        # =====================================================
        #            СБОРКА АТОМОВ И ЗАПРОСА
        # =====================================================
        def build_atom(pred, args):
            parts = []
            for val, is_var in args:
                if is_var.get():
                    parts.append("X")
                else:
                    if not val.get():
                        raise ValueError("Не все аргументы заполнены")
                    parts.append(val.get())
            return f"{pred.get()}({', '.join(parts)})"

        def build():
            try:
                atom_a = build_atom(pred_a, args_a)
                atom_b = build_atom(pred_b, args_b) if constraint.get() != "NONE" else None
            except ValueError as e:
                messagebox.showerror("Ошибка", str(e))
                return

            q = quant.get()
            c = constraint.get()

            # ---------- формирование строки ----------
            if q == "NONE":
                query = atom_a

            elif q == "WHY":
                query = f"WHY {atom_a}"

            elif q == "NOT":
                query = f"NOT {atom_a}"

            elif q == "EXISTS":
                if c == "NONE":
                    query = f"EXISTS X {atom_a}"
                elif c == "AND":
                    query = f"EXISTS X {atom_a} & {atom_b}"

            elif q == "FORALL":
                if c == "NONE":
                    query = f"FORALL X {atom_a}"
                elif c == "IMPLIES":
                    query = f"FORALL X {atom_a} -> {atom_b}"

            else:
                messagebox.showerror("Ошибка", "Некорректная комбинация")
                return

            self.query_entry.delete(0, tk.END)
            self.query_entry.insert(0, query)
            win.destroy()

        tk.Button(
            win,
            text="Сформировать запрос",
            width=25,
            command=build
        ).grid(row=8, column=1, sticky="w", padx=5, pady=10)



if __name__ == "__main__":
    root = tk.Tk()
    ExpertSystemGUI(root)
    root.mainloop()
