import random
from prime_number import generate_prime, miller_rabin, show_trace, gcd
from rsa_cypher import GenerateKeyPair, Encrypt, Decrypt, Sign, Verify, SendKey, ReceiveKey


BITS = 256
ROUNDS = 20
PREVIOUS_PRIMES = None
#PREVIOUS_PRIMES = (
#69363145030451147526836392672278265586286233649331677074523937739419558306337, 
#69399244967410130762578674833295365002522800096898421446997136286380793037039,
#70341480921784671428341045453773913533744110646796264711554301084412400150583, 
#74713150466897872389240076557239035824640339346927135051653039909172765772629)


def generate_two_pairs():
    rejected = []
    if PREVIOUS_PRIMES is not None:
        p, q, p1, q1 = PREVIOUS_PRIMES
        passed, base = miller_rabin(p, ROUNDS)
        if not passed:
            raise ValueError("p не пройшло перевірку простоти")
        numbers = [p, q, p1, q1]
        if len(set(numbers)) != 4 or any(
            number.bit_length() < BITS or not miller_rabin(number, ROUNDS)[0]
            for number in numbers
        ):
            raise ValueError("Збережені числа не відповідають вимогам")
    else:
        numbers = []
        bases = []
        while len(numbers) < 4:
            value, rejected_now, base = generate_prime(bits=BITS, rounds=ROUNDS)
            rejected.extend(rejected_now)
            if value not in numbers:
                numbers.append(value)
                bases.append(base)
        p, q, p1, q1 = numbers
        base = bases[0]

    if p * q > p1 * q1:
        p, q, p1, q1 = p1, q1, p, q
        if PREVIOUS_PRIMES is None:
            base = bases[2]
        else:
            _, base = miller_rabin(p, ROUNDS)
    return (p, q, p1, q1), rejected, base

if __name__ == "__main__":

    (p, q, p1, q1), rejected, base = generate_two_pairs()
    n_a, n_b = p * q, p1 * q1

    print("=== 1. Перевірка простоти (Міллер–Рабін, одна основа) ===")
    show_trace(p, base)

    print("\n=== 2. Параметри абонентів A і B ===")
    for name, number in (("p", p), ("q", q), ("p1", p1), ("q1", q1)):
        print(f"{name} = {number} ({number.bit_length()} біт)")
    print(f"n_A = pq = {n_a}\nn_B = p1*q1 = {n_b}")
    print("n_A <= n_B:", n_a <= n_b)
    print("Відхилено кандидатів:", len(rejected))
    if rejected:
        print("Перші відхилені:", rejected[:5])
    elif PREVIOUS_PRIMES is not None:
        print("Використано збережені числа; генерація кандидатів пропущена")

    public_a, private_a = GenerateKeyPair(p, q)
    public_b, private_b = GenerateKeyPair(p1, q1)
    e, n = public_a
    d, _, _ = private_a
    phi = (p - 1) * (q - 1)

    print("\n=== 3. Ключі RSA ===")
    print(f"A: (e, n) = {public_a}\nA: d = {d}")
    print(f"B: (e1, n1) = {public_b}\nB: d1 = {private_b[0]}")
    print(f"phi(n_A) = {phi}")
    print("gcd(e, phi) = 1:", gcd(e, phi) == 1)
    print("(e*d) mod phi = 1:", e * d % phi == 1)
    print("n_A = p*q:", n == p * q)

    message = random.randrange(1, n_a)
    print("\n=== 4. Шифрування і цифровий підпис ===")
    print("Повідомлення M =", message)
    for name, public_key, private_key in (
        ("A", public_a, private_a), ("B", public_b, private_b)
    ):
        ciphertext = Encrypt(message, public_key)
        decrypted_message = Decrypt(ciphertext, private_key)
        signed_message = Sign(message, private_key)
        print(f"{name}: C = {ciphertext}")
        print(f"{name}: M' = {decrypted_message}; M' == M: {decrypted_message == message}")
        print(f"{name}: S = {signed_message[1]}; Verify: {Verify(signed_message, public_key)}")

    k = random.randrange(1, n_a)
    signature = Sign(k, private_a)[1]
    packet = SendKey(k, private_a, public_b)
    recovered_key = Decrypt(packet[0], private_b)
    recovered_signature = Decrypt(packet[1], private_b)
    accepted_key = ReceiveKey(packet, private_b, public_a)

    print("\n=== 5. Передавання ключа A -> B ===")
    print(f"k = {k}\nS = {signature}")
    print(f"k1 = {packet[0]}\nS1 = {packet[1]}")
    print(f"B: k' = {recovered_key}\nB: S' = {recovered_signature}")
    print("Підпис підтверджено:", Verify((recovered_key, recovered_signature), public_a))
    print("Отримано правильний ключ:", accepted_key == k)
    print("Конфіденційність забезпечує відкритий ключ B, справжність — секретний ключ A.")
    
