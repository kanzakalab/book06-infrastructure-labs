"""PolicyDesk's golden set for the labs: 60 questions about Ledgerline's (fictional) policies, in three registers.

Each case names the policy that answers it and the fact a correct answer must contain.
"""

from __future__ import annotations

POLICIES = {
    "POL-REFUND-01": "Refunds on monthly plans are allowed within 30 days of payment.",
    "POL-REFUND-02": "Annual plans may be refunded within 45 days of payment.",
    "POL-VAT-01": "VAT is computed per invoice line at 15 percent; VAT-0X lines are exempt.",
    "POL-INV-01": "A paid invoice is never edited; corrections are made with a credit note.",
    "POL-PAY-01": "bKash and Nagad payments are confirmed within 2 working days.",
    "POL-DATA-01": "Invoice data is kept for 6 years.",
}

# (question in English, question in Bangla, question in Banglish, policy id, fact a correct answer contains)
TOPICS = [
    ("How long do I have to ask for a refund on a monthly plan?", "মাসিক প্ল্যানে রিফান্ড চাওয়ার সময় কত দিন?",
     "monthly plan e refund koto din er moddhe chaite hobe?", "POL-REFUND-01", "30 days"),
    ("Can I get a refund on an annual plan after a month?", "বার্ষিক প্ল্যানে এক মাস পরে কি রিফান্ড পাব?",
     "annual plan e ek mash pore refund pabo?", "POL-REFUND-02", "45 days"),
    ("What VAT rate goes on an invoice line?", "ইনভয়েসের লাইনে ভ্যাট কত?",
     "invoice line e VAT koto?", "POL-VAT-01", "15 percent"),
    ("Can you change an invoice I already paid?", "পরিশোধ করা ইনভয়েস কি বদলানো যায়?",
     "paid invoice ki change kora jay?", "POL-INV-01", "credit note"),
    ("When is a bKash payment confirmed?", "বিকাশ পেমেন্ট কখন নিশ্চিত হয়?",
     "bKash payment kokhon confirm hoy?", "POL-PAY-01", "2 working days"),
    ("How long do you keep my invoices?", "আমার ইনভয়েস কত দিন রাখা হয়?",
     "amar invoice koto din rakha hoy?", "POL-DATA-01", "6 years"),
    ("Is there VAT on exempt items?", "অব্যাহতিপ্রাপ্ত পণ্যে কি ভ্যাট আছে?",
     "exempt item e ki VAT ache?", "POL-VAT-01", "exempt"),
    ("Do I pay VAT per line or on the total?", "ভ্যাট কি প্রতি লাইনে না মোট অঙ্কে?",
     "VAT ki proti line e na total e?", "POL-VAT-01", "per invoice line"),
    ("Can I cancel my annual plan and get money back?", "বার্ষিক প্ল্যান বাতিল করে কি টাকা ফেরত পাব?",
     "annual plan cancel kore taka ferot pabo?", "POL-REFUND-02", "45 days"),
    ("I made a mistake on a paid invoice. What now?", "পরিশোধিত ইনভয়েসে ভুল হয়েছে, এখন কী করব?",
     "paid invoice e bhul hoyeche, ekhon ki korbo?", "POL-INV-01", "credit note"),
    ("How fast is a Nagad payment confirmed?", "নগদ পেমেন্ট কত দ্রুত নিশ্চিত হয়?",
     "Nagad payment koto taratari confirm hoy?", "POL-PAY-01", "2 working days"),
    ("Is a refund possible 20 days after paying for a monthly plan?", "মাসিক প্ল্যানে ২০ দিন পরে কি রিফান্ড সম্ভব?",
     "monthly plan e 20 din pore refund possible?", "POL-REFUND-01", "30 days"),
    ("Do you delete invoices after a year?", "এক বছর পরে কি ইনভয়েস মুছে ফেলা হয়?",
     "ek bochor pore ki invoice delete kore dao?", "POL-DATA-01", "6 years"),
    ("What is the VAT on a VAT-0X line?", "VAT-0X লাইনে ভ্যাট কত?",
     "VAT-0X line e VAT koto?", "POL-VAT-01", "exempt"),
    ("Who fixes a wrong amount on a paid invoice?", "পরিশোধিত ইনভয়েসে ভুল অঙ্ক কে ঠিক করে?",
     "paid invoice er bhul amount ke thik kore?", "POL-INV-01", "credit note"),
    ("Can I get a refund on a monthly plan after six weeks?", "ছয় সপ্তাহ পরে মাসিক প্ল্যানে রিফান্ড পাব?",
     "chhoy shoptah pore monthly plan e refund pabo?", "POL-REFUND-01", "30 days"),
    ("How many working days until my bKash payment shows?", "বিকাশ পেমেন্ট দেখাতে কত কর্মদিবস লাগে?",
     "bKash payment dekhate koto working day lage?", "POL-PAY-01", "2 working days"),
    ("Is there a refund window for annual plans?", "বার্ষিক প্ল্যানের রিফান্ডের সময়সীমা আছে?",
     "annual plan er refund er time limit ache?", "POL-REFUND-02", "45 days"),
    ("How long is invoice data retained?", "ইনভয়েসের তথ্য কত দিন সংরক্ষিত থাকে?",
     "invoice data koto din store thake?", "POL-DATA-01", "6 years"),
    ("What VAT applies to a normal line?", "সাধারণ লাইনে কোন ভ্যাট প্রযোজ্য?",
     "normal line e kon VAT lage?", "POL-VAT-01", "15 percent"),
]

LANGS = ("en", "bn", "banglish")


def cases() -> list[dict]:
    """60 cases: every topic in English, Bangla, and Banglish."""
    out = []
    for i, (en, bn, bl, pid, fact) in enumerate(TOPICS, 1):
        for lang, q in zip(LANGS, (en, bn, bl)):
            out.append({"id": f"G{i:02d}-{lang}", "lang": lang, "question": q, "policy_id": pid, "fact": fact})
    return out
