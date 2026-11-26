import hashlib
from datetime import datetime, timedelta, timezone
from backend.app.core.database import SessionLocal, engine, Base
from backend.app.core.security import hash_password
from backend.app.models.models import (
    User, Order, OrderItem, Ticket, Message, Refund, Escalation, AuditEvent
)
from backend.app.models.enums import (
    UserRole, TicketStatus, TicketPriority, RefundStatus,
    EscalationDecision, MessageSenderType
)


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if users already seeded
        existing_admin = db.query(User).filter(User.email == "admin@example.com").first()
        if existing_admin:
            print("Database already contains seed data. Resetting or skipping...")
            # We can clear and reseed to ensure clean test state
            db.query(AuditEvent).delete()
            db.query(Escalation).delete()
            db.query(Refund).delete()
            db.query(Message).delete()
            db.query(Ticket).delete()
            db.query(OrderItem).delete()
            db.query(Order).delete()
            db.query(User).delete()
            db.commit()

        now = datetime.now(timezone.utc)
        default_pwd = hash_password("Password123!")

        # 1. Create Users
        customer1 = User(
            name="Aarav Sharma",
            email="customer1@example.com",
            password_hash=default_pwd,
            role=UserRole.CUSTOMER,
            created_at=now - timedelta(days=60)
        )
        customer2 = User(
            name="Priya Patel",
            email="customer2@example.com",
            password_hash=default_pwd,
            role=UserRole.CUSTOMER,
            created_at=now - timedelta(days=60)
        )
        agent = User(
            name="Rohan Verma",
            email="agent@example.com",
            password_hash=default_pwd,
            role=UserRole.AGENT,
            created_at=now - timedelta(days=60)
        )
        admin = User(
            name="Aditi Rao",
            email="admin@example.com",
            password_hash=default_pwd,
            role=UserRole.ADMIN,
            created_at=now - timedelta(days=60)
        )

        db.add_all([customer1, customer2, agent, admin])
        db.commit()
        db.refresh(customer1)
        db.refresh(customer2)
        db.refresh(agent)
        db.refresh(admin)

        # 2. Create Orders
        # Order 1: Eligible (<₹5,000, within window)
        order1 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=3),
            total_amount=2499.0,
            created_at=now - timedelta(days=7)
        )
        db.add(order1)
        db.flush()
        item1 = OrderItem(
            order_id=order1.id,
            name="Wireless Bluetooth Earbuds",
            category="Electronics",
            price=2499.0,
            qty=1
        )
        db.add(item1)

        # Order 2: Expired Window (>14 days for Clothing)
        order2 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=30),
            total_amount=1800.0,
            created_at=now - timedelta(days=35)
        )
        db.add(order2)
        db.flush()
        item2 = OrderItem(
            order_id=order2.id,
            name="Cotton Summer Floral Dress",
            category="Clothing",
            price=1800.0,
            qty=1
        )
        db.add(item2)

        # Order 3: > ₹5,000 (Requires escalation, high value)
        order3 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=2),
            total_amount=24999.0,
            created_at=now - timedelta(days=5)
        )
        db.add(order3)
        db.flush()
        item3 = OrderItem(
            order_id=order3.id,
            name="4K Ultra HD Smart LED TV 55-inch",
            category="Electronics",
            price=24999.0,
            qty=1
        )
        db.add(item3)

        # Order 4: Already Refunded
        order4 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=4),
            total_amount=3200.0,
            created_at=now - timedelta(days=8)
        )
        db.add(order4)
        db.flush()
        item4 = OrderItem(
            order_id=order4.id,
            name="Ceramic Dinner Set (24 Pcs)",
            category="Home & Kitchen",
            price=3200.0,
            qty=1
        )
        db.add(item4)

        # Order 5: Belongs to Priya (Customer 2) - Books
        order5 = Order(
            customer_id=customer2.id,
            status="delivered",
            delivery_date=now - timedelta(days=1),
            total_amount=1200.0,
            created_at=now - timedelta(days=3)
        )
        db.add(order5)
        db.flush()
        item5 = OrderItem(
            order_id=order5.id,
            name="Clean Architecture & System Design",
            category="Books",
            price=1200.0,
            qty=1
        )
        db.add(item5)

        # Order 6: Aarav - High Value Headphones (> ₹5,000, Escalation)
        order6 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=1),
            total_amount=8499.0,
            created_at=now - timedelta(days=4)
        )
        db.add(order6)
        db.flush()
        db.add(OrderItem(
            order_id=order6.id,
            name="Noise-Cancelling Over-Ear Headphones Pro",
            category="Electronics",
            price=8499.0,
            qty=1
        ))

        # Order 7: Aarav - Gaming Keyboard (< ₹5,000, Active Ticket)
        order7 = Order(
            customer_id=customer1.id,
            status="delivered",
            delivery_date=now - timedelta(days=2),
            total_amount=3850.0,
            created_at=now - timedelta(days=5)
        )
        db.add(order7)
        db.flush()
        db.add(OrderItem(
            order_id=order7.id,
            name="Mechanical Gaming Keyboard RGB",
            category="Electronics",
            price=3850.0,
            qty=1
        ))

        # Order 8: Priya - High Value Silk Saree (> ₹5,000, Escalation)
        order8 = Order(
            customer_id=customer2.id,
            status="delivered",
            delivery_date=now - timedelta(days=2),
            total_amount=6999.0,
            created_at=now - timedelta(days=5)
        )
        db.add(order8)
        db.flush()
        db.add(OrderItem(
            order_id=order8.id,
            name="Kanjeevaram Designer Silk Saree",
            category="Clothing",
            price=6999.0,
            qty=1
        ))

        # Order 9: Priya - High Value Espresso Machine (> ₹5,000, Escalation)
        order9 = Order(
            customer_id=customer2.id,
            status="delivered",
            delivery_date=now - timedelta(days=3),
            total_amount=14500.0,
            created_at=now - timedelta(days=6)
        )
        db.add(order9)
        db.flush()
        db.add(OrderItem(
            order_id=order9.id,
            name="Espresso Coffee Machine 15-Bar",
            category="Home & Kitchen",
            price=14500.0,
            qty=1
        ))

        # Order 10: Priya - Already Refunded Book Combo
        order10 = Order(
            customer_id=customer2.id,
            status="delivered",
            delivery_date=now - timedelta(days=5),
            total_amount=899.0,
            created_at=now - timedelta(days=8)
        )
        db.add(order10)
        db.flush()
        db.add(OrderItem(
            order_id=order10.id,
            name="Atomic Habits & Deep Work Combo",
            category="Books",
            price=899.0,
            qty=1
        ))

        db.commit()

        # 3. Create Tickets, Refunds, Messages & Escalations for Aarav, Priya, Agent, and Admin

        # Ticket 1 (Aarav - Order 4 Already Refunded, reviewed by Agent Rohan)
        ticket_ref = Ticket(
            customer_id=customer1.id,
            order_id=order4.id,
            subject="Refund for Ceramic Dinner Set",
            description="The dinner set arrived with two chipped plates. Requesting refund.",
            category="Home & Kitchen",
            status=TicketStatus.RESOLVED,
            priority=TicketPriority.MEDIUM,
            created_at=now - timedelta(days=2)
        )
        db.add(ticket_ref)
        db.flush()

        idempotency_key1 = hashlib.sha256(f"{order4.id}_{ticket_ref.id}_3200.0".encode("utf-8")).hexdigest()
        refund_ref1 = Refund(
            order_id=order4.id,
            ticket_id=ticket_ref.id,
            amount=3200.0,
            reason="Damaged items upon delivery",
            status=RefundStatus.PROCESSED,
            requested_by=customer1.id,
            reviewed_by=agent.id,
            idempotency_key=idempotency_key1,
            created_at=now - timedelta(days=2)
        )
        db.add(refund_ref1)
        db.add_all([
            Message(ticket_id=ticket_ref.id, sender_type=MessageSenderType.CUSTOMER, content="Hello, my plates were chipped.", created_at=now - timedelta(days=2, hours=1)),
            Message(ticket_id=ticket_ref.id, sender_type=MessageSenderType.AGENT, content="I have processed your refund of ₹3,200 for the chipped dinner set.", created_at=now - timedelta(days=2)),
        ])

        # Ticket 2 (Priya - Order 10 Already Refunded, reviewed by Admin Aditi)
        ticket_priya_ref = Ticket(
            customer_id=customer2.id,
            order_id=order10.id,
            subject="Missing bookmark & damaged book spine",
            description="The Atomic Habits book spine arrived bent. Requesting refund.",
            category="Books",
            status=TicketStatus.RESOLVED,
            priority=TicketPriority.LOW,
            created_at=now - timedelta(days=3)
        )
        db.add(ticket_priya_ref)
        db.flush()

        idempotency_key2 = hashlib.sha256(f"{order10.id}_{ticket_priya_ref.id}_899.0".encode("utf-8")).hexdigest()
        refund_ref2 = Refund(
            order_id=order10.id,
            ticket_id=ticket_priya_ref.id,
            amount=899.0,
            reason="Damaged book spine upon delivery",
            status=RefundStatus.PROCESSED,
            requested_by=customer2.id,
            reviewed_by=admin.id,
            idempotency_key=idempotency_key2,
            created_at=now - timedelta(days=3)
        )
        db.add(refund_ref2)
        db.add_all([
            Message(ticket_id=ticket_priya_ref.id, sender_type=MessageSenderType.CUSTOMER, content="My book combo arrived with a bent spine.", created_at=now - timedelta(days=3, hours=1)),
            Message(ticket_id=ticket_priya_ref.id, sender_type=MessageSenderType.AGENT, content="✅ Your refund of ₹899.00 has been processed to your original payment method.", created_at=now - timedelta(days=3)),
        ])

        # Ticket 3 (Aarav - Order 7 Active In-Progress)
        ticket_aarav_kb = Ticket(
            customer_id=customer1.id,
            order_id=order7.id,
            subject="RGB backlight flickering on keyboard",
            description="Some keys on Order #7 Mechanical Gaming Keyboard are not lighting up properly.",
            category="Electronics",
            status=TicketStatus.IN_PROGRESS,
            priority=TicketPriority.MEDIUM,
            created_at=now - timedelta(hours=6)
        )
        db.add(ticket_aarav_kb)
        db.flush()
        db.add_all([
            Message(ticket_id=ticket_aarav_kb.id, sender_type=MessageSenderType.CUSTOMER, content=ticket_aarav_kb.description, created_at=now - timedelta(hours=6)),
            Message(ticket_id=ticket_aarav_kb.id, sender_type=MessageSenderType.AGENT, content="📦 I checked Order #7 (Mechanical Gaming Keyboard RGB, ₹3,850). It is within the 7-day Electronics return window. Would you prefer an instant refund or free replacement?", created_at=now - timedelta(hours=6)),
        ])

        # Ticket 4 (Priya - Order 5 Active In-Progress)
        ticket_priya_book = Ticket(
            customer_id=customer2.id,
            order_id=order5.id,
            subject="Torn pages in Clean Architecture book",
            description="Chapters 4 and 5 in Order #5 have torn pages. Can I get a replacement or refund?",
            category="Books",
            status=TicketStatus.IN_PROGRESS,
            priority=TicketPriority.MEDIUM,
            created_at=now - timedelta(hours=4)
        )
        db.add(ticket_priya_book)
        db.flush()
        db.add_all([
            Message(ticket_id=ticket_priya_book.id, sender_type=MessageSenderType.CUSTOMER, content=ticket_priya_book.description, created_at=now - timedelta(hours=4)),
            Message(ticket_id=ticket_priya_book.id, sender_type=MessageSenderType.AGENT, content="📦 I checked Order #5 (Clean Architecture & System Design, ₹1,200). Books have a 15-day return window and this is eligible for an immediate ₹1,200 refund or free replacement!", created_at=now - timedelta(hours=4)),
        ])

        # Escalation Tickets (2 for Aarav, 2 for Priya — assigned across Rohan Agent & Aditi Admin)
        t_esc1 = Ticket(
            customer_id=customer1.id,
            order_id=order3.id,
            subject="TV screen flicker - refund requested",
            description="My 55-inch Smart LED TV (Order #3) has continuous screen flicker. Please issue a full refund of ₹24,999.",
            category="Electronics",
            status=TicketStatus.ESCALATED,
            priority=TicketPriority.HIGH,
            created_at=now - timedelta(hours=5)
        )
        db.add(t_esc1)
        db.flush()
        db.add_all([
            Message(ticket_id=t_esc1.id, sender_type=MessageSenderType.CUSTOMER, content=t_esc1.description, created_at=now - timedelta(hours=5)),
            Message(ticket_id=t_esc1.id, sender_type=MessageSenderType.AGENT, content="Order #3 (₹24,999) exceeds our ₹5,000 automated limit. Escalated to senior support staff for review.", created_at=now - timedelta(hours=5)),
        ])
        db.add(Escalation(
            ticket_id=t_esc1.id,
            summary="High-value refund request for Order #3 (4K Ultra HD Smart LED TV 55-inch, ₹24,999).",
            priority=TicketPriority.HIGH,
            assigned_to=agent.id,
            decision=EscalationDecision.PENDING,
            internal_note="Assigned to Rohan Verma for DOA verification."
        ))

        t_esc2 = Ticket(
            customer_id=customer1.id,
            order_id=order6.id,
            subject="Headphones dead on arrival - refund",
            description=f"Order #{order6.id} headphones are not charging out of the box. Requesting full refund of ₹8,499.",
            category="Electronics",
            status=TicketStatus.ESCALATED,
            priority=TicketPriority.URGENT,
            created_at=now - timedelta(hours=3)
        )
        db.add(t_esc2)
        db.flush()
        db.add_all([
            Message(ticket_id=t_esc2.id, sender_type=MessageSenderType.CUSTOMER, content=t_esc2.description, created_at=now - timedelta(hours=3)),
            Message(ticket_id=t_esc2.id, sender_type=MessageSenderType.AGENT, content=f"Order #{order6.id} (₹8,499) exceeds ₹5,000. Escalated to senior staff for urgent DOA review.", created_at=now - timedelta(hours=3)),
        ])
        db.add(Escalation(
            ticket_id=t_esc2.id,
            summary=f"DOA refund request for Order #{order6.id} (Noise-Cancelling Over-Ear Headphones Pro, ₹8,499).",
            priority=TicketPriority.URGENT,
            decision=EscalationDecision.PENDING,
            internal_note="High-value electronics DOA claim (> ₹5,000)."
        ))

        t_esc3 = Ticket(
            customer_id=customer2.id,
            order_id=order8.id,
            subject="Wrong colour delivered & damaged border",
            description=f"Received wrong colour for Order #{order8.id} Silk Saree and zari border is torn. Requesting ₹6,999 refund.",
            category="Clothing",
            status=TicketStatus.ESCALATED,
            priority=TicketPriority.HIGH,
            created_at=now - timedelta(hours=4)
        )
        db.add(t_esc3)
        db.flush()
        db.add_all([
            Message(ticket_id=t_esc3.id, sender_type=MessageSenderType.CUSTOMER, content=t_esc3.description, created_at=now - timedelta(hours=4)),
            Message(ticket_id=t_esc3.id, sender_type=MessageSenderType.AGENT, content=f"Order #{order8.id} (₹6,999) exceeds ₹5,000. Escalated to staff for review.", created_at=now - timedelta(hours=4)),
        ])
        db.add(Escalation(
            ticket_id=t_esc3.id,
            summary=f"Wrong colour & damaged item refund for Order #{order8.id} (Kanjeevaram Designer Silk Saree, ₹6,999).",
            priority=TicketPriority.HIGH,
            assigned_to=admin.id,
            decision=EscalationDecision.PENDING,
            internal_note="Assigned to Aditi Rao (Admin) for approval."
        ))

        t_esc4 = Ticket(
            customer_id=customer2.id,
            order_id=order9.id,
            subject="Espresso machine leaking water - refund",
            description=f"Order #{order9.id} espresso machine is leaking water on first use. Requesting full refund of ₹14,500.",
            category="Home & Kitchen",
            status=TicketStatus.ESCALATED,
            priority=TicketPriority.URGENT,
            created_at=now - timedelta(hours=2)
        )
        db.add(t_esc4)
        db.flush()
        db.add_all([
            Message(ticket_id=t_esc4.id, sender_type=MessageSenderType.CUSTOMER, content=t_esc4.description, created_at=now - timedelta(hours=2)),
            Message(ticket_id=t_esc4.id, sender_type=MessageSenderType.AGENT, content=f"Order #{order9.id} (₹14,500) exceeds ₹5,000. Escalated to senior support staff.", created_at=now - timedelta(hours=2)),
        ])
        db.add(Escalation(
            ticket_id=t_esc4.id,
            summary=f"Defective appliance refund request for Order #{order9.id} (Espresso Coffee Machine 15-Bar, ₹14,500).",
            priority=TicketPriority.URGENT,
            decision=EscalationDecision.PENDING,
            internal_note="High-value kitchen appliance defect (> ₹5,000)."
        ))

        # Audit events for existing refunds
        db.add_all([
            AuditEvent(
                actor_id=agent.id,
                action="refund_processed",
                entity_type="refund",
                entity_id=1,
                metadata_json='{"amount": 3200.0, "order_id": 4}',
                created_at=now - timedelta(days=2)
            ),
            AuditEvent(
                actor_id=admin.id,
                action="refund_processed",
                entity_type="refund",
                entity_id=2,
                metadata_json='{"amount": 899.0, "order_id": 10}',
                created_at=now - timedelta(days=3)
            ),
        ])

        db.commit()
        print("Database successfully seeded for Aarav, Priya, Agent, and Admin!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
