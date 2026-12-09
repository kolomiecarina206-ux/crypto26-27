# Підключаємо Counter для підрахунку частот біграм та літер,
# а permutations — для перебору пар найчастіших біграм
from collections import Counter
from itertools import permutations

# Алфавіт на 31 літеру (без «ё», а «ъ» замінено на «ь» на своєму місці)
ALPHABET = "абвгдежзийклмнопрстуфхцчшщьыэюя"
M = len(ALPHABET)      # кількість літер в алфавіті (m = 31)
M2 = M * M             # кількість можливих біграм (m^2 = 961)
CHAR_TO_IDX = {ch: i for i, ch in enumerate(ALPHABET)}

# 5 найчастіших біграм російської мови (за методичкою)
TOP_RU_BIGRAMS = ["ст", "но", "то", "на", "ен"]
# Заборонені біграми, яких не буває у змістовному російському тексті
FORBIDDEN_BIGRAMS = {"аь", "оь", "уь", "ыь", "эь", "юь", "яь", "еь", "иь", "йь", "ьь", "жы", "шы"}


# Читаємо файл із автоматичним вибором кодування (utf-8, cp1251, cp866)
def read_text_auto(filepath: str) -> str:
    for enc in ("utf-8", "cp1251", "cp866"):
        try:
            with open(filepath, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Не вдалося визначити кодування файлу {filepath}")


# Розширений алгоритм Евкліда: повертає (НСД, u, v), де a*u + b*v = НСД(a, b)
def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    if b == 0:
        return a, 1, 0
    g, x1, y1 = extended_gcd(b, a % b)
    return g, y1, x1 - (a // b) * y1


# Пошук оберненого елемента a^(-1) за модулем n
def mod_inverse(a: int, n: int) -> int | None:
    g, x, _ = extended_gcd(a % n, n)
    if g != 1:
        return None  # оберненого елемента не існує, якщо НСД != 1
    return x % n


# Розв'язання лінійного порівняння a*x ≡ b (mod n) з поверненням усіх розв'язків
def solve_linear_congruence(a: int, b: int, n: int) -> list[int]:
    a %= n
    b %= n
    d, _, _ = extended_gcd(a, n)
    if b % d != 0:
        return []  # розв'язків немає
    a1, b1, n1 = a // d, b // d, n // d
    inv = mod_inverse(a1, n1)
    if inv is None:
        return []
    x0 = (b1 * inv) % n1
    # Якщо d > 1, порівняння має рівно d розв'язків
    return [x0 + k * n1 for k in range(d)]


# Переведення біграми у число від 0 до 960: X = x1 * 31 + x2
def bigram_to_num(bg: str) -> int:
    return CHAR_TO_IDX[bg[0]] * M + CHAR_TO_IDX[bg[1]]


# Зворотне переведення числа у біграму з двох літер
def num_to_bigram(num: int) -> str:
    return ALPHABET[num // M] + ALPHABET[num % M]


# Розшифрування списку числових біграм за ключем (a, b): X = a^(-1) * (Y - b) mod 961
def decrypt(ct_nums: list[int], a: int, b: int) -> str | None:
    a_inv = mod_inverse(a, M2)
    if a_inv is None:
        return None
    return "".join(num_to_bigram((a_inv * (y - b)) % M2) for y in ct_nums)


# Автоматичний розпізнавач змістовного російського тексту
def is_meaningful_russian(text: str) -> bool:
    n = len(text)
    if n == 0:
        return False
    counts = Counter(text)
    # 1. Перевіряємо частоти найчастіших літер мови («о», «а», «е»)
    if not (0.08 <= counts["о"] / n <= 0.14):
        return False
    if not (0.05 <= counts["а"] / n <= 0.11):
        return False
    if not (0.06 <= counts["е"] / n <= 0.12):
        return False
    # 2. Перевіряємо, що рідкісні літери («ф», «щ») не зустрічаються занадто часто
    if counts["ф"] / n > 0.02 or counts["щ"] / n > 0.02:
        return False
    # 3. Перевіряємо відсутність заборонених біграм на перетині («аь», «жы», «шы» тощо)
    forbidden_hits = sum(1 for i in range(n - 1) if text[i:i + 2] in FORBIDDEN_BIGRAMS)
    return (forbidden_hits / n) < 0.002


def main() -> None:
    raw_ct = read_text_auto("10.txt")
    # Залишаємо лише літери нашого 31-символьного алфавіту
    ct = "".join(ch for ch in raw_ct.lower().replace("ё", "е").replace("ъ", "ь") if ch in CHAR_TO_IDX)
    if len(ct) % 2 != 0:
        ct = ct[:-1]

    # Розбиваємо шифртекст на неперетинні біграми та знаходимо 5 найчастіших
    bigrams = [ct[i:i + 2] for i in range(0, len(ct), 2)]
    top_ct = Counter(bigrams).most_common(5)
    print(f"Довжина шифртексту: {len(ct)} символів ({len(bigrams)} біграм)")
    print("Топ-5 найчастіших біграм шифртексту:", top_ct)

    ct_nums = [bigram_to_num(bg) for bg in bigrams]
    top_ct_bgs = [bg for bg, _ in top_ct]

    checked_keys = set()
    multi_solutions_count = 0
    found_results = []

    # Перебираємо пари зіставлень між топ-5 біграмами мови та шифртексту
    for x1_bg, x2_bg in permutations(TOP_RU_BIGRAMS, 2):
        x1, x2 = bigram_to_num(x1_bg), bigram_to_num(x2_bg)
        dx = (x1 - x2) % M2

        for y1_bg, y2_bg in permutations(top_ct_bgs, 2):
            y1, y2 = bigram_to_num(y1_bg), bigram_to_num(y2_bg)
            dy = (y1 - y2) % M2

            # Розв'язуємо рівняння a * (X* - X**) ≡ (Y* - Y**) (mod 961)
            solutions_a = solve_linear_congruence(dx, dy, M2)
            if len(solutions_a) > 1:
                multi_solutions_count += 1

            for a in solutions_a:
                # Перевіряємо умову існування ключа: НСД(a, 31) == 1
                if extended_gcd(a, M)[0] != 1:
                    continue
                b = (y1 - a * x1) % M2
                if (a, b) in checked_keys:
                    continue
                checked_keys.add((a, b))

                # Розшифровуємо та перевіряємо текст автоматичним розпізнавачем
                pt = decrypt(ct_nums, a, b)
                if pt and is_meaningful_russian(pt):
                    found_results.append((a, b, x1_bg, y1_bg, x2_bg, y2_bg, pt))

    print(f"Перевірено зіставлень пар: {20 * 20}")
    print(f"Випадків із кількома розв'язками порівняння (d > 1): {multi_solutions_count}")
    print(f"Унікальних допустимих кандидатів на ключ (a, b): {len(checked_keys)}")

    for a, b, x1_bg, y1_bg, x2_bg, y2_bg, pt in found_results:
        print(f"\nЗнайдено правильний ключ: a = {a}, b = {b}")
        print(f"Зіставлення біграм: '{x1_bg}' -> '{y1_bg}', '{x2_bg}' -> '{y2_bg}'")
        print(f"Початок розшифрованого тексту:\n{pt[:400]}")
        with open("decrypted_10.txt", "w", encoding="utf-8") as out:
            out.write(pt)


if __name__ == "__main__":
    main()