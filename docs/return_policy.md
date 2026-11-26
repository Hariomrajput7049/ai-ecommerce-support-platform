# E-Commerce Return & Refund Policy

This document defines the return windows, refund eligibility criteria, and escalation requirements for our e-commerce platform.

## Overview
Customers may request returns and refunds on orders according to category-specific return windows calculated from the verified delivery date. All refund requests are verified server-side against delivery logs, order ownership, item category, and remaining refundable balances.

---

## Category Return Windows

### Electronics
- **Return Window**: 7 days from delivery date.
- **Conditions**: Devices must be in original condition with packaging, manuals, and accessories included. Serial numbers must match our dispatch records.
- **Exceptions**: Opened software or hygiene-related items (e.g. in-ear headphones) cannot be returned once opened unless proven defective upon arrival.

### Clothing & Fashion
- **Return Window**: 14 days from delivery date.
- **Conditions**: Unworn, unwashed, with all original tags attached.
- **Exceptions**: Undergarments and swimwear are final sale and non-returnable for hygiene reasons.

### Books & Media
- **Return Window**: 15 days from delivery date.
- **Conditions**: Unmarked pages, undamaged covers, and intact bindings.
- **Exceptions**: Digital downloads, audiobooks, or activated access codes are non-refundable.

### Home & Kitchen
- **Return Window**: 10 days from delivery date.
- **Conditions**: Unused, clean, and in original packaging.
- **Exceptions**: Custom-assembled furniture or consumable kitchen items cannot be returned.

### Perishables & Groceries
- **Return Window**: 0 days (Non-returnable).
- **Conditions**: Fresh produce, flowers, dairy, and grocery items cannot be returned due to health and safety regulations.
- **Exceptions**: If items arrived spoiled, damaged, or past their expiration date, customers should escalate with photo evidence for agent review.

---

## General Refund Rules & Thresholds

1. **Ownership Requirement**:
   A refund request can only be filed by the authenticated customer who purchased the order. Requests for orders belonging to another account are denied with a 404 (Not Found).

2. **Window Expiration**:
   If the days elapsed between delivery date and the refund request exceed the category return window, the item is marked as expired and the refund is automatically rejected.

3. **High-Value Escalation Threshold (> ₹5,000)**:
   Any refund request where the requested amount exceeds ₹5,000 (INR 5,000) cannot be automatically processed by the AI support agent or automated service. The system must create an escalation record for human support staff review.

4. **Maximum Refundable Amount**:
   The refundable amount cannot exceed the order total minus any previous approved or processed refunds for that order. Multiple partial refunds cannot sum to more than the original purchase amount.

5. **Already Refunded Orders**:
   An order or item that has already received full refund credit cannot be refunded again.

6. **Idempotent Execution**:
   Every refund transaction generates an idempotency key derived from `hash(order_id, ticket_id, amount)`. Retried or duplicate requests return the existing record and will not create duplicate financial credits.

---

## Six Core Return & Exchange Policy Clauses (India 2026)

1. **Clause 1 — Return Window**:
   Customers may request a return or exchange within the category-specific window (7, 10, 14, or 15 days) counted from the verified delivery date.
2. **Clause 2 — Condition & Quality Check**:
   Returned items must be unused, unwashed, with original tags, MRP sticker, invoice, accessories, cables, serial number, and original packaging intact. Electronics units undergo a testing step upon arrival before refund approval.
3. **Clause 3 — Return Shipping**:
   The store covers reverse pickup / return shipping if the item arrived damaged, defective, wrong, or late. For change-of-mind returns (where permitted), the buyer pays return shipping.
4. **Clause 4 — Exchange vs Refund**:
   Customers may request an exchange for another size/colour (for clothing, subject to stock) or dead-on-arrival replacement (for electronics/books), or a refund to the original payment method.
5. **Clause 5 — Refund Method & Timeline**:
   Once the returned item passes checking/inspection, refunds are processed to the original payment method (UPI back to UPI, card back to card) within **5–7 working days** (automated instant approvals typically reflect in 3–5 business days). For **Cash on Delivery (COD)** orders, refunds are issued via **UPI or bank transfer** to the account provided by the customer.
6. **Clause 6 — Exclusions**:
   Innerwear, opened cosmetics, perishables, customised items, gift cards, and activated digital access codes are final sale and non-returnable. **Statutory Exception:** Exclusions do NOT apply if an item arrives defective, damaged, misdescribed, spurious, or delivered later than the stated delivery schedule (except force majeure).

---

## Consumer Protection (E-Commerce) Rules, 2020 Compliance

- **Defective / Misdescribed / Late Goods (Rule 7(4) & Rule 6(3))**:
  We never refuse to take back goods or refuse a refund if the item is defective (e.g., torn book pages, dead-on-arrival electronics), deficient, spurious, does not match advertised features, or is delivered past the stated delivery schedule (excluding force majeure).
- **Complaint Acknowledgement & Redressal**:
  Every consumer complaint is acknowledged within **48 hours** and redressed within **1 month** of receipt.
- **Grievance Officer**:
  Our Grievance Officer's name, designation, and contact details are displayed in the platform footer and policy page for escalation of unresolved disputes.
- **How Return Requests Are Worked**:
  1. Acknowledge the request within 48 hours and schedule reverse pickup / share tracking.
  2. Approve or decline strictly against the stated policy clause (citing the exact clause number).
  3. Inspect the item on arrival (condition, completeness, serial number).
  4. Refund to the original payment method (or UPI/bank transfer for COD) within 5–7 working days after inspection passes.

