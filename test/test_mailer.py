import unittest

from services.mailer import make_sender

CFG = {"smtp_host": "smtp.gmail.com", "smtp_port": 465, "username": "u@gmail.com", "password": "pw",
       "sender": "Personel Planlama <u@gmail.com>"}


class FakeSMTP:
    log = []

    def __init__(self, host, port):
        FakeSMTP.log.append(("connect", host, port))

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def login(self, user, pw):
        FakeSMTP.log.append(("login", user, pw))

    def send_message(self, msg):
        FakeSMTP.log.append(("send", msg["To"], msg["Subject"], msg.get_content().strip()))


class MailerTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.log = []

    def test_mesaj_gonderilir(self):
        make_sender(CFG, smtp_factory=FakeSMTP)("erdem@example.com", "Kod", "Kodunuz: 4821")
        self.assertEqual(FakeSMTP.log[0], ("connect", "smtp.gmail.com", 465))
        self.assertEqual(FakeSMTP.log[1], ("login", "u@gmail.com", "pw"))
        self.assertEqual(FakeSMTP.log[2], ("send", "erdem@example.com", "Kod", "Kodunuz: 4821"))

    def test_eksik_ayar_hata_verir(self):
        with self.assertRaises(ValueError) as cm:
            make_sender({"smtp_host": "x"}, smtp_factory=FakeSMTP)
        self.assertIn("password", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
