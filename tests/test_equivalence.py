import unittest
from app.knowledge.catalogue import resolve,scan,CATALOGUE
from app.knowledge.equivalence import compare,alternatives
from app.registry.ledger_ocr import drafts
from app.understanding.schema import Reading

class Codes(unittest.TestCase):
    def test_alias(self):
        self.assertEqual(resolve("6205 2rs"),"6205-2RS")
        self.assertEqual(compare("A42","A-42")[0],"exact")
        self.assertEqual(resolve("6205–2RS"),"6205-2RS")
    def test_no_partial_match(self):
        for x in ["6205-2RS-C3","6205-2RS/C3","6205-2RS C3","6205-2R5","16205-2RS","6205-2RS1"]:
            self.assertEqual(scan(x),[])
    def test_candidates(self):
        self.assertGreaterEqual(len(CATALOGUE),50)
        self.assertEqual(scan("SKF 6205-2RS\nA42"),["6205-2RS","A-42"])
    def test_manual_review(self):
        self.assertEqual(alternatives("6205-2RS")[0]["code"],"6205-ZZ")
        self.assertEqual(compare("6205-2RS","6205-ZZ")[0],"conditional")
        self.assertIsNone(compare("6205-2RS","6204-2RS"))
        self.assertIsNone(compare("A42","B42"))
        self.assertIsNone(compare("A42","A44"))
    def test_no_guess(self):
        for status,code in [("uncertain","6205-2RS"),("absent",""),("clear","6205-2RS-C3")]:
            self.assertFalse(Reading.from_model(dict(code_status=status,category="bearing",visible_code=code)).candidates)
    def test_zz_ambiguity(self):
        from unittest.mock import patch
        from app.understanding.schema import inspect
        with patch("app.understanding.ocr.read_ocr",return_value="6205-22"):
            result=inspect("dummy")
            self.assertFalse(result.candidates)
            self.assertIn("letters Z",result.hint)

    def test_ledger(self):
        a,b=drafts("A42 7\n6205-2R5 6")
        self.assertEqual((a["code"],a["qty"]),("A-42",7))
        self.assertFalse(b["code"])
