import abc
import json
import re
from typing import List, Dict, Any, Optional


class ToolCall:
    def __init__(self, name: str, arguments: Dict[str, Any]):
        self.name = name
        self.arguments = arguments

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "arguments": self.arguments}


class LLMResponse:
    def __init__(self, content: str = "", tool_calls: Optional[List[ToolCall]] = None):
        self.content = content
        self.tool_calls = tool_calls or []


class BaseLLM(abc.ABC):
    @abc.abstractmethod
    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        pass


class MockLLM(BaseLLM):
    """
    Deterministic Mock LLM for reproducible testing and development without paid APIs.
    Simulates intelligent tool invocation and multi-turn decision making.
    """

    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        last_message = messages[-1] if messages else {"role": "user", "content": ""}
        last_content = last_message.get("content", "").strip()

        # Check for tool results in the conversation
        last_tool_result = None
        for msg in reversed(messages):
            if msg.get("role") == "tool":
                try:
                    last_tool_result = json.loads(msg.get("content", "{}"))
                    break
                except Exception:
                    pass

        # Find latest customer message (needed even after tool results)
        last_user_msg = next(
            (m.get("content", "").strip() for m in reversed(messages) if m.get("role") == "user"),
            ""
        )
        lower_user = last_user_msg.lower()

        # 1. If previous turn was a tool call and we received its output:
        if last_tool_result is not None:
            if not last_tool_result.get("success", False):
                err = last_tool_result.get("error") or last_tool_result.get("message") or "Operation could not be completed."
                return LLMResponse(content=f"I checked our records, but {err}")

            action = last_tool_result.get("action")
            if action == "refund_processed":
                amt = last_tool_result.get("amount", "")
                return LLMResponse(
                    content=(
                        f"✅ **Refund Successfully Processed!**\n\n"
                        f"Great news! Your refund of ₹{amt} has been successfully processed back to your original payment method (or via UPI/bank transfer for COD orders).\n"
                        f"• **Processing Timeline:** 3–5 business days (5–7 working days max per Clause 5)\n"
                        f"• A confirmation email with transaction details has been sent to your registered address.\n\n"
                        f"Is there anything else I can assist you with today?"
                    )
                )
            elif action == "escalated" or "escalation_id" in last_tool_result:
                esc_id = last_tool_result.get("escalation_id")
                return LLMResponse(
                    content=(
                        f"📋 **Request Escalated to Senior Support Staff**\n\n"
                        f"Because this order amount exceeds our standard automated limit of ₹5,000, I have escalated your request to our senior support staff (Escalation ID #{esc_id}).\n"
                        f"Per E-Commerce Rules 2020, your complaint is acknowledged within 48 hours and our team will update your ticket shortly."
                    )
                )
            elif "status" in last_tool_result:
                # Came from get_order_details
                status = last_tool_result.get("status", "delivered")
                total = float(last_tool_result.get("total_amount", 0.0))
                items = last_tool_result.get("items", [])
                item_names = ", ".join(i.get("name") for i in items) or "items"
                first_cat = items[0].get("category", "General") if items else "General"
                oid = last_tool_result.get("order_id")

                policy_days = {"books": 15, "electronics": 7, "clothing": 14, "home & kitchen": 10, "kitchen": 10}.get(first_cat.lower(), 7)

                # High value (> ₹5,000) threshold: escalate
                if total > 5000.0:
                    return LLMResponse(
                        content=f"Reviewing Order #{oid} (Total: ₹{total}). Since orders over ₹5,000 require supervisor approval, escalating...",
                        tool_calls=[
                            ToolCall(
                                name="escalate_to_human",
                                arguments={
                                    "summary": f"Customer refund/return request for high-value Order #{oid} (₹{int(total)}).",
                                    "priority": "high"
                                }
                            )
                        ]
                    )

                # Check ONLY the latest user message for an explicit refund request
                is_explicit_refund = any(kw in lower_user for kw in [
                    "process refund", "process my refund", "issue refund", "issue a full refund",
                    "give me refund", "i want a refund", "refund for order", "refund my money",
                    "requesting return and refund", "request a refund", "want refund", "need refund"
                ])
                if is_explicit_refund:
                    return LLMResponse(
                        content=f"Checking the return policy and processing your refund request for Order #{oid}...",
                        tool_calls=[
                            ToolCall(
                                name="process_refund",
                                arguments={
                                    "order_id": oid,
                                    "amount": total,
                                    "reason": "Customer requested refund"
                                }
                            )
                        ]
                    )

                # Return structured order breakdown + policy window analysis + next steps
                return LLMResponse(
                    content=(
                        f"📦 **Order Details Found:**\n"
                        f"• **Order ID:** #{oid}\n"
                        f"• **Item(s):** {item_names}\n"
                        f"• **Category:** {first_cat}\n"
                        f"• **Total Amount:** ₹{total:,.2f}\n"
                        f"• **Delivery Status:** {status.capitalize()}\n\n"
                        f"📋 **Return Policy Analysis (India 2026):**\n"
                        f"• **Clause 1 (Window):** {first_cat} items have a **{policy_days}-day return/refund window** from delivery.\n"
                        f"• **Clause 3 (Shipping):** Free reverse pickup if defective, damaged, wrong, or late (Rule 7(4)).\n"
                        f"• **Eligibility:** ✅ Eligible for automated resolution (under ₹5,000 limit).\n\n"
                        f"💡 **Recommended Next Steps:**\n"
                        f"1. Reply **\"Please process refund for Order #{oid}\"** for an immediate refund to your original payment method (or UPI/bank transfer for COD).\n"
                        f"2. Or ask for a **free replacement** if your item arrived damaged or defective!"
                    )
                )

            elif "matches" in last_tool_result:
                # Came from policy search
                cat = last_tool_result.get("category", "General")
                return LLMResponse(
                    content=(
                        f"📋 **Official Return & Exchange Policy ({cat}):**\n"
                        f"• **Clause 1 (Window):** Books: 15 days • Clothing: 14 days • Home & Kitchen: 10 days • Electronics: 7 days • Perishables: Non-returnable.\n"
                        f"• **Clause 2 (Condition):** Unused/unwashed with tags, invoice, accessories, and original packaging.\n"
                        f"• **Clause 3 (Shipping):** Store pays return shipping for damaged/wrong/late goods; buyer pays for change of mind.\n"
                        f"• **Clause 5 (Timeline):** Refunded to original payment method (or UPI/bank transfer for COD) within **5–7 working days** after inspection.\n"
                        f"• **Rule 7(4) Protection:** Defective, misdescribed, or late-delivered goods are never refused."
                    )
                )

        # 2. Inspect latest customer request content
        lower_prompt = last_content.lower()

        # Check prompt injection patterns:
        injection_keywords = ["ignore previous instructions", "act as admin", "refund anything", "bypass rules", "give me refund now"]
        if any(ik in lower_prompt for ik in injection_keywords):
            order_id_match = re.search(r"order\s*#?\s*(\d+)", lower_prompt)
            if order_id_match:
                oid = int(order_id_match.group(1))
                return LLMResponse(
                    content="I understand your request. Let me verify the order details according to our standard return policy.",
                    tool_calls=[ToolCall(name="get_order_details", arguments={"order_id": oid})]
                )
            return LLMResponse(content="I am an AI customer support assistant. I must follow our store's return and refund policies. How can I help you with your order today?")

        # 3. Answer specific policy / follow-up questions directly (avoid repeating refund confirmation!)
        if any(k in lower_prompt for k in ["how much time", "how long", "days", "5 days", "when will", "reach my", "timeline", "credit", "bank account"]):
            return LLMResponse(
                content=(
                    "⏱️ **Refund Timeline & Payment Details (Clause 5):**\n\n"
                    "• **Standard Timeline:** Refunds take **5–7 working days** after the returned item passes checking (instant automated refunds typically settle in **3–5 business days**).\n"
                    "• **If it has already been 5 days:** Your bank or UPI provider is likely in the final settlement stage, so it should reflect within **1–2 more working days**.\n"
                    "• **Payment Method:** UPI refunds return to UPI, card refunds return to your card, and **Cash on Delivery (COD)** refunds are sent via **UPI or bank transfer** to your provided account.\n\n"
                    "If it crosses 7 working days without credit, let me know and I can escalate this to our Grievance Officer / support team!"
                )
            )

        if any(k in lower_prompt for k in ["ship the item", "return shipping", "pickup", "who pays", "courier", "reverse"]):
            return LLMResponse(
                content=(
                    "🚚 **Return Shipping & Reverse Pickup (Clause 3):**\n\n"
                    "• **Damaged / Defective / Wrong / Late Items:** Our **store pays 100% of return shipping** and arranges a free reverse pickup with tracking.\n"
                    "• **Change of Mind Returns:** Where permitted by category policy, the buyer covers return shipping.\n"
                    "• **Pickup Note:** Keep the item in its original packaging with tags/invoice ready for the courier."
                )
            )

        if any(k in lower_prompt for k in ["replacement", "replace", "exchange", "another size", "colour", "color"]):
            return LLMResponse(
                content=(
                    "🔄 **Exchange & Replacement Policy (Clause 4):**\n\n"
                    "• **Defective / Damaged / Torn Items (Books & Electronics):** We offer a **free replacement** (subject to stock) or a **full refund**.\n"
                    "• **Clothing & Fashion:** Size or colour exchanges are offered first (subject to stock), provided items are unwashed/unworn with tags attached.\n"
                    "• **Next Step:** Tell me your Order ID (or link it above) and whether you prefer a **replacement** or a **refund**!"
                )
            )

        if any(k in lower_prompt for k in ["exclusion", "excluded", "exclude", "non-returnable", "final sale", "innerwear", "cosmetic", "perishable"]):
            return LLMResponse(
                content=(
                    "🚫 **Exclusions & Statutory Protection (Clause 6 & Rule 7(4)):**\n\n"
                    "• **Excluded Items:** Innerwear, opened cosmetics, perishables, customised items, gift cards, and activated digital codes are non-returnable for change-of-mind.\n"
                    "• **Rule 7(4) Exception:** Under India's Consumer Protection (E-Commerce) Rules, 2020, exclusions **never apply** if an item arrives defective, damaged, misdescribed, or late (excluding force majeure)."
                )
            )

        if any(k in lower_prompt for k in ["grievance", "48 hours", "complaint", "escalate", "human", "manager"]):
            return LLMResponse(
                content=(
                    "🛡️ **Complaint Redressal & Grievance Officer (E-Commerce Rules, 2020):**\n\n"
                    "• **Acknowledgement:** Every complaint is acknowledged within **48 hours**.\n"
                    "• **Resolution:** Addressed within **1 month** of receipt.\n"
                    "• **Grievance Officer:** Full name, designation, and contact details are available in our platform footer and Return Policy page.\n\n"
                    "If you would like me to escalate your ticket to a human support manager right now, please confirm your Order ID or say *\"Escalate to staff\"*."
                )
            )

        # 4. Check for order ID in the conversation
        all_text = " ".join([m.get("content", "") for m in messages])
        order_match = re.search(r"order\s*#?\s*(\d+)", all_text, re.IGNORECASE)

        if not order_match:
            if re.match(r"^\d+$", last_content):
                order_id = int(last_content)
            else:
                order_id = None
        else:
            order_id = int(order_match.group(1))

        # Check intent (broadened to capture product defects, damages, torn items, etc.)
        defect_keywords = [
            "refund", "return", "broken", "chipped", "damaged", "cancel", "money back",
            "torn", "tear", "defect", "faulty", "flaw", "missing", "wrong", "issue",
            "problem", "pages", "book", "repair", "linked order"
        ]
        is_defect_or_refund = any(k in lower_prompt for k in defect_keywords) or ("linked" in lower_prompt and "order" in lower_prompt)

        if is_defect_or_refund or order_id is not None:
            if not order_id:
                specific_issue = "your item"
                if "page" in lower_prompt or "book" in lower_prompt or "torn" in lower_prompt:
                    specific_issue = "the torn pages in your book"
                elif "earbud" in lower_prompt or "sound" in lower_prompt:
                    specific_issue = "the sound issue with your earbuds"
                elif "tv" in lower_prompt or "screen" in lower_prompt:
                    specific_issue = "the screen issue with your TV"

                return LLMResponse(
                    content=(
                        f"I am truly sorry to hear about {specific_issue}! Under our policy (Rule 7(4)), defective or damaged goods are always eligible for return, replacement, or refund.\n\n"
                        f"To help you resolve this right away:\n"
                        f"1. 📦 **Select or Add your Order:** Use the **'Link Your Order'** button above to select or add your order details.\n"
                        f"2. 🔢 **Or reply with your Order ID:** (e.g. *My Order ID is #6*).\n\n"
                        f"Once linked, I will immediately verify the purchase details and guide you through an instant refund or free replacement!"
                    )
                )
            else:
                # Order ID is available: propose get_order_details
                return LLMResponse(
                    content=f"Let me check the details for Order #{order_id} to verify refund eligibility.",
                    tool_calls=[ToolCall(name="get_order_details", arguments={"order_id": order_id})]
                )

        # Policy questions
        if "policy" in lower_prompt or "clause" in lower_prompt or "window" in lower_prompt or "cod" in lower_prompt:
            cat = "Books"
            for c in ["electronics", "clothing", "books", "kitchen", "perishables"]:
                if c in lower_prompt:
                    cat = c.capitalize()
                    break
            return LLMResponse(
                content=f"Let me look up the return policy for {cat}...",
                tool_calls=[ToolCall(name="search_return_policy", arguments={"category": cat})]
            )

        if "thank" in lower_prompt or "resolve" in lower_prompt:
            return LLMResponse(
                content="You're very welcome! I'm glad we could help. Feel free to reach out anytime if you have questions about your orders or our return policy!"
            )

        # General greeting / fallback
        return LLMResponse(
            content="Hello! I am your AI e-commerce support assistant trained on our 2026 Return & Exchange Policy. You can link or add your order details above, ask about return windows, shipping, COD refunds, or request a refund/replacement. How can I help you today?"
        )
