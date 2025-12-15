from logic import *

def parse_term(t):
    return Var(t) if t[0].isupper() else t

def parse_atom(s):
    s = s.strip()
    if "(" not in s or not s.endswith(")"):
        raise ValueError("Неверный формат атома. Используйте: Predicate(arg1, arg2)")

    name, args = s.split("(", 1)
    args = args[:-1]  # убрать ')'

    return Atom(
        name.strip(),
        tuple(parse_term(a.strip()) for a in args.split(","))
    )

def parse_body_part(s):
    s = s.strip()
    if s.startswith("NOT "):
        return Not(parse_atom(s[4:].strip()))
    return parse_atom(s)

def load_kb(path):
    domain, facts, rules = [], [], []

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if "," in line and not "(" in line:
                domain = [x.strip() for x in line.split(",")]

            elif ":-" in line:
                head, body = line.split(":-")
                parts = [parse_body_part(p) for p in body.split("&")]
                rules.append(Rule(parse_atom(head.strip()),
                                  parts[0] if len(parts) == 1 else And(tuple(parts))))
            else:
                facts.append(parse_atom(line))

    return domain, facts, rules

def parse_query(s):
    s = s.strip()

    # ---------- NOT ----------
    if s.startswith("NOT "):
        return ("NOT", parse_atom(s[4:].strip()))
    
    # ---------- Запрещенные комбинации -----------
    if s.startswith("EXISTS") and "->" in s:
        raise ValueError("Некорректная формула: EXISTS с импликацией")

    if s.startswith("FORALL") and "&" in s:
        raise ValueError("Некорректная формула: FORALL с конъюнкцией")

    # ---------- FORALL с условием ----------
    if s.startswith("FORALL") and "->" in s:
        _, var, rest = s.split(None, 2)
        left, right = rest.split("->", 1)
        return (
            "FORALL_IF",
            Var(var),
            parse_atom(left.strip()),
            parse_atom(right.strip())
        )

    # ---------- EXISTS с AND ----------
    if s.startswith("EXISTS") and "&" in s:
        _, var, rest = s.split(None, 2)
        parts = [parse_body_part(p.strip()) for p in rest.split("&")]
        return ("EXISTS_AND", Var(var), parts)

    # ---------- EXISTS (простой) ----------
    if s.startswith("EXISTS"):
        _, var, rest = s.split(None, 2)
        return ("EXISTS", Var(var), parse_atom(rest))

    # ---------- FORALL (простой) ----------
    if s.startswith("FORALL"):
        _, var, rest = s.split(None, 2)
        return ("FORALL", Var(var), parse_atom(rest))

    # ---------- обычный атом ----------
    return ("ATOM", parse_atom(s))


def parse_fact_line(s):
    return parse_atom(s)


def parse_rule_line(s):
    if ":-" not in s:
        raise ValueError("Правило должно иметь вид: Head :- Body")

    head, body = s.split(":-", 1)
    parts = [parse_body_part(p.strip()) for p in body.split("&")]

    return Rule(
        parse_atom(head.strip()),
        parts[0] if len(parts) == 1 else And(tuple(parts))
    )

