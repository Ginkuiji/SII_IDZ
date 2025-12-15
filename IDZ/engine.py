from logic import *

class KnowledgeBase:
    def __init__(self, domain):
        self.domain = domain
        self.facts = set()
        self.explanations = {}
        self.rules = []

    def add_domain(self, items):
        for x in items:
            if x not in self.domain:
                self.domain.append(x)

    def add_fact(self, atom):
        self.facts.add(atom)

    def add_rule(self, rule):
        self.rules.append(rule)

# -------------------------------
# Унификация атомов
# -------------------------------
def unify_atoms(a: Atom, b: Atom, subst=None):
    subst = subst or {}
    if a.pred != b.pred or len(a.args) != len(b.args):
        return None

    for x, y in zip(a.args, b.args):
        if isinstance(x, Var):
            subst[x.name] = y
        elif isinstance(y, Var):
            subst[y.name] = x
        elif x != y:
            return None
    return subst

def apply_subst(atom: Atom, subst):
    return Atom(
        atom.pred,
        tuple(subst.get(arg.name, arg) if isinstance(arg, Var) else arg
              for arg in atom.args)
    )

# -------------------------------
# Проверка тела правила
# -------------------------------
def match_body(body, facts):
    if isinstance(body, Atom):
        results = []
        for f in facts:
            subst = unify_atoms(body, f, {})
            if subst is not None:
                results.append(subst)
        return results

    if isinstance(body, Not):
        # NOT P истинно, если P НЕ выводится
        for f in facts:
            if unify_atoms(body.part, f, {}) is not None:
                return []
        return [{}]

    if isinstance(body, And):
        substitutions = [{}]
        for part in body.parts:
            new_subs = []
            for subst in substitutions:
                if isinstance(part, Not):
                    instantiated = apply_subst(part.part, subst)
                    if any(unify_atoms(instantiated, f, {}) is not None for f in facts):
                        continue
                    new_subs.append(subst)
                else:
                    instantiated = apply_subst(part, subst)
                    for f in facts:
                        s2 = unify_atoms(instantiated, f, subst.copy())
                        if s2 is not None:
                            new_subs.append(s2)
            substitutions = new_subs
        return substitutions

    raise TypeError("Unsupported rule body")


# -------------------------------
# Прямой логический вывод
# -------------------------------
def forward_chain(kb):
    """
    Двухфазный прямой вывод:
    1) правила БЕЗ NOT
    2) правила С NOT
    """

    # ---------- вспомогательная функция ----------
    def has_not(rule):
        if isinstance(rule.body, Not):
            return True
        if isinstance(rule.body, And):
            return any(isinstance(p, Not) for p in rule.body.parts)
        return False

    # ---------- ФАЗА 1: правила без NOT ----------
    changed = True
    while changed:
        changed = False

        for rule in kb.rules:
            if has_not(rule):
                continue  # пропускаем правила с NOT

            substitutions = match_body(rule.body, kb.facts)

            for subst in substitutions:
                head = apply_subst(rule.head, subst)
                if head not in kb.facts:
                    kb.facts.add(head)
                    kb.explanations[head] = (rule, subst)
                    changed = True

    # ---------- ФАЗА 2: правила с NOT ----------
    changed = True
    while changed:
        changed = False

        for rule in kb.rules:
            if not has_not(rule):
                continue  # только правила с NOT

            substitutions = match_body(rule.body, kb.facts)

            for subst in substitutions:
                head = apply_subst(rule.head, subst)
                if head not in kb.facts:
                    kb.facts.add(head)
                    kb.explanations[head] = (rule, subst)
                    changed = True

# -------------------------------
# Переменные
# -------------------------------
def query_with_vars(kb, query: Atom):
    """
    Возвращает список подстановок для переменных запроса
    """
    results = []
    for fact in kb.facts:
        subst = unify_atoms(query, fact, {})
        if subst is not None:
            results.append(subst)
    return results

# -------------------------------
# EXIST, FORALL
# -------------------------------
def query_exists(kb, var, atom):
    for c in kb.domain:
        instantiated = Atom(
            atom.pred,
            tuple(c if a == var else a for a in atom.args)
        )
        if instantiated in kb.facts:
            return True
    return False


def query_forall(kb, var, atom):
    for c in kb.domain:
        instantiated = Atom(
            atom.pred,
            tuple(c if a == var else a for a in atom.args)
        )
        if instantiated not in kb.facts:
            return False
    return True

# -------------------------------
# Объяснения
# -------------------------------
def explain(kb, atom, level=0):
    indent = "  " * level
    text = ""

    if atom not in kb.facts:
        return indent + f"• {pretty_atom(atom)} — не выводится из базы знаний\n"

    # Если факт не был выведен — сразу сообщаем
    if atom not in kb.explanations:
        return indent + f"• {pretty_atom(atom)} — исходный факт\n"

    rule, subst = kb.explanations[atom]

    if level == 0:
        text += f"Почему {pretty_atom(atom)}?\n\n"

    text += indent + "Применено правило:\n"
    text += indent + f"  {pretty_rule(rule)}\n\n"

    if subst:
        text += indent + "Подстановка:\n"
        for k, v in subst.items():
            text += indent + f"  {k} = {v}\n"
        text += "\n"

    text += indent + "Обоснование:\n"

    body_parts = rule.body.parts if isinstance(rule.body, And) else [rule.body]

    for part in body_parts:
        if isinstance(part, Not):
            neg = apply_subst(part.part, subst)
            if neg not in kb.facts:
                text += indent + f"  ✓ NOT {pretty_atom(neg)} — условие выполнено\n"
            else:
                text += indent + f"  ✗ NOT {pretty_atom(neg)} — условие не выполнено\n"
        else:
            inst = apply_subst(part, subst)
            text += indent + f"  ✓ {pretty_atom(inst)} — истинно\n"

    return text

def explain_why_not(kb, atom):
    text = f"Почему {pretty_atom(atom)} НЕ выводится?\n\n"

    applicable = False

    for rule in kb.rules:
        if rule.head.pred != atom.pred:
            continue

        applicable = True
        text += f"Проверялось правило:\n  {pretty_rule(rule)}\n"

        body_parts = rule.body.parts if isinstance(rule.body, And) else [rule.body]

        for part in body_parts:
            if isinstance(part, Not):
                inst = apply_subst(part.part, {})
                if inst in kb.facts:
                    text += f"  ✗ NOT {pretty_atom(inst)} — ложно (факт доказан)\n"
                else:
                    text += f"  ✓ NOT {pretty_atom(inst)} — истинно\n"
            else:
                if part in kb.facts:
                    text += f"  ✓ {pretty_atom(part)} — истинно\n"
                else:
                    text += f"  ✗ {pretty_atom(part)} — не доказано\n"

        text += "\n"

    if not applicable:
        text += "В базе знаний нет правил, выводящих данный предикат.\n"

    return text


def explain_with_vars(kb, query: Atom):
    substitutions = query_with_vars(kb, query)

    if not substitutions:
        return "Решений не найдено.\n"

    text = f"Почему {pretty_atom(query)}?\n\n"

    for i, subst in enumerate(substitutions, 1):
        ground = apply_subst(query, subst)
        text += f"Вариант {i}:\n"
        text += explain(kb, ground, level=1)
        text += "\n"

    return text


def query_not(kb, atom):
    return atom not in kb.facts

def atom_to_str(atom: Atom):
    args = ", ".join(str(a) for a in atom.args)
    return f"{atom.pred}({args})"


def rule_to_str(rule: Rule):
    head = atom_to_str(rule.head)

    if isinstance(rule.body, And):
        parts = []
        for p in rule.body.parts:
            if isinstance(p, Not):
                parts.append(f"NOT {atom_to_str(p.part)}")
            else:
                parts.append(atom_to_str(p))
        body = " & ".join(parts)
    elif isinstance(rule.body, Not):
        body = f"NOT {atom_to_str(rule.body.part)}"
    else:
        body = atom_to_str(rule.body)

    return f"{head} :- {body}"

def save_kb_to_file(kb: KnowledgeBase, path: str):
    with open(path, "w", encoding="utf-8") as f:
        # DOMAIN
        f.write("# DOMAIN\n")
        f.write(", ".join(kb.domain) + "\n\n")

        # FACTS
        f.write("# FACTS\n")
        for fact in sorted(kb.facts, key=str):
            f.write(atom_to_str(fact) + "\n")

        # RULES
        f.write("\n# RULES\n")
        for rule in kb.rules:
            f.write(rule_to_str(rule) + "\n")


def pretty_atom(atom: Atom) -> str:
    args = ", ".join(str(a) for a in atom.args)
    return f"{atom.pred}({args})"


def pretty_rule(rule: Rule) -> str:
    head = pretty_atom(rule.head)

    if isinstance(rule.body, And):
        parts = []
        for p in rule.body.parts:
            if isinstance(p, Not):
                parts.append(f"NOT {pretty_atom(p.part)}")
            else:
                parts.append(pretty_atom(p))
        body = " & ".join(parts)
    elif isinstance(rule.body, Not):
        body = f"NOT {pretty_atom(rule.body.part)}"
    else:
        body = pretty_atom(rule.body)

    return f"{head} :- {body}"


def query_forall_if(kb, var, cond, cons):
    for c in kb.domain:
        c_atom = apply_subst(cond, {var.name: c})
        if c_atom in kb.facts:
            cons_atom = apply_subst(cons, {var.name: c})
            if cons_atom not in kb.facts:
                return False
    return True


def query_exists_and(kb, var, parts):
    for c in kb.domain:
        ok = True
        for part in parts:
            inst = apply_subst(
                part.part if isinstance(part, Not) else part,
                {var.name: c}
            )
            if isinstance(part, Not):
                if inst in kb.facts:
                    ok = False
            else:
                if inst not in kb.facts:
                    ok = False
        if ok:
            return True
    return False
