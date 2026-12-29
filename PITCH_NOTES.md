# Pitch notes

**One line:** AI reads the invoice, plain rules decide, and every hold goes to a named person with a specific question.

## Before you start
- Run one scan (02) beforehand. The first OCR takes about 4 seconds to load.
- Press **Reset demo**.

## Demo order (about 7 minutes)
1. **01 clean match**: open each step. Then **process it again**: rejected as already received.
2. **02 scan**: no text in the PDF, so it uses OCR. The arithmetic check also proves the scan was read correctly.
3. **05, 06, 07, 08, 10**: the edge cases below.
4. **Results and queue**: open 08, choose a PO, approve with a reason. Show the balance change under *PO spreadsheet*.
5. **All samples** if there is time: 5 approved, 4 held, 1 returned, 1 rejected.

## The four edge cases

| Case | Why a simple check gets it wrong | What this does |
|---|---|---|
| **05 Split PO, over-billed** | Invoice is ₹1,86,000 on a ₹6,20,000 PO, so it looks fine alone | Adds earlier bills. Only ₹1,55,000 was left, so it is ₹31,000 over. Hold |
| **06 Same bill, new number** vs **07 monthly bill** | 06 has a new number *and* fits the PO balance. 07 has the same vendor, amount and PO as last month but is genuine | Scores the signals. 06 gets 125, held. 07 has a different service period, approved |
| **08 No PO number, two POs fit** | Picking the best match would be a coin toss | Accepts a guess only if it is clearly ahead. Asks the two requesters. Compare with 09, where one PO clearly wins |
| **10 Changed bank account** | Vendor, PO, price and total are all correct | Held for a call to the number *on file*. Nothing is sent to the sender |

## Assumptions
- No goods receipt data, so this is a two-way match (invoice against PO). A receipt check would be the first addition.
- The PO spreadsheet is the truth for vendors, prices and bank accounts.
- PO amounts are before tax, so invoices are compared before tax.
- Tolerance is 2% or ₹5,000, whichever is smaller, and applies to the **whole PO**. Per invoice, a vendor could use it again on every bill.
- Above ₹5,00,000 a person always signs off.
- One PO per invoice, in rupees. Credit notes, foreign currency and multi-PO invoices are not covered.
- Invoices arrive as files. Reading the mailbox is not built.

## Questions to expect
- **Why not let AI decide?** Payment decisions must be repeatable and explainable. AI handles the messy part, which is reading.
- **What if AI invents a value?** Key values must appear on the page, and the sums must add up. Otherwise it is held.
- **Why hold 06 and not reject it?** Same number and amount is certain, so reject. A changed number is only likely, and wrongly rejecting a real bill hurts the vendor.
- **Why does security outrank everything?** Otherwise an invoice with a fake bank account *and* a missing date would trigger a friendly email to the fraudster.
- **How did you choose the thresholds?** They are starting guesses. With real history I would measure wrong approvals and unnecessary holds, then tune them.
- **What breaks at scale?** Two copies processed at the same moment. It needs a database lock on vendor plus invoice number.
