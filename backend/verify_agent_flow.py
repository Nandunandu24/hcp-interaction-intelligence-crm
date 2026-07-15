import os
import sys
import io
from datetime import date

# Reconfigure stdout to support UTF-8 characters (emojis) on Windows
sys.stdout.reconfigure(encoding='utf-8')

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models.hcp import HCP as HCPModel
from app.models.interaction import Interaction as InteractionModel
from app.models.followup import FollowUp as FollowUpModel
from app.agent.graph import graph
from langchain_core.messages import HumanMessage, AIMessage

def run_verification():
    print("==================================================")
    print("STARTING HCP INTERACTION INTELLIGENCE AGENT VERIFICATION")
    print("==================================================")

    # 1. Reset database tables for clean test run
    db = SessionLocal()
    try:
        # Clear existing test data
        db.query(FollowUpModel).delete()
        db.query(InteractionModel).delete()
        db.query(HCPModel).delete()
        db.commit()
        
        # Seed default HCPs
        print("[DB] Seeding default HCPs...")
        hcp1 = HCPModel(hcp_code="HCP001", name="Dr. Rajesh Kumar", specialty="Cardiology", organization="Metro Cardio Hospital")
        hcp2 = HCPModel(hcp_code="HCP002", name="Dr. Priya Sharma", specialty="Endocrinology", organization="Apex Diabetes Clinic")
        hcp3 = HCPModel(hcp_code="HCP003", name="Dr. Meera Rao", specialty="General Medicine", organization="City Health Care")
        hcp4 = HCPModel(hcp_code="HCP004", name="Dr. Arjun Patel", specialty="Diabetology", organization="Patel Endocrine Center")
        db.add_all([hcp1, hcp2, hcp3, hcp4])
        db.commit()
        print("[DB] Seeding complete!")
    except Exception as e:
        print(f"[DB] Error seeding: {e}")
        db.rollback()
        db.close()
        sys.exit(1)

    # Session ID for LangGraph memory
    session_id = "verification-session-123"
    config = {"configurable": {"thread_id": session_id}}
    
    # helper function to call the graph
    def send_msg(message_text: str):
        print(f"\nUSER: '{message_text}'")
        input_state = {
            "user_input": message_text,
            "messages": [HumanMessage(content=message_text)]
        }
        res = graph.invoke(input_state, config=config)
        
        # Get AI message
        ai_msg = ""
        for msg in reversed(res.get("messages", [])):
            if isinstance(msg, AIMessage):
                ai_msg = msg.content
                break
                
        print(f"INTENT: {res.get('intent')}")
        print(f"REQUIRES CONFIRMATION: {res.get('requires_confirmation')}")
        print(f"INTERACTION ID IN SESSION: {res.get('interaction_id')}")
        print(f"AI RESPONSE:\n{ai_msg}\n")
        return res

    # --------------------------------------------------
    # DEMO SEQUENCE 1: Find Dr. Rajesh
    # --------------------------------------------------
    print("--- DEMO 1: HCP Search ---")
    res1 = send_msg("Find Dr. Rajesh")
    assert res1.get("intent") == "SEARCH_HCP", "Intent should be SEARCH_HCP"
    assert res1.get("tool_result", {}).get("status") == "success", "Search should be successful"
    assert len(res1.get("tool_result", {}).get("hcps", [])) > 0, "Should return at least one HCP"
    print("PASS: HCP Search verified.")

    # --------------------------------------------------
    # DEMO SEQUENCE 2: Log interaction description (No save yet)
    # --------------------------------------------------
    print("--- DEMO 2: Log Interaction - Description (Extraction Only) ---")
    desc = "Met Dr. Rajesh today. Discussed CardioPlus and patient adherence. He was positive about the product. Shared the CardioPlus brochure and distributed 2 samples. Follow up next week."
    res2 = send_msg(desc)
    assert res2.get("intent") == "LOG_INTERACTION", "Intent should be LOG_INTERACTION"
    assert res2.get("requires_confirmation") is True, "Should require confirmation"
    
    # Check database: no interaction should be logged yet!
    db_count = db.query(InteractionModel).count()
    assert db_count == 0, f"Database should contain 0 interactions, found {db_count}"
    print("PASS: Log Interaction confirmation step verified. No insert made yet.")

    # --------------------------------------------------
    # DEMO SEQUENCE 3: Confirm and log interaction
    # --------------------------------------------------
    print("--- DEMO 3: Log Interaction - Confirm & Log ---")
    res3 = send_msg("Confirm log")
    assert res3.get("intent") == "LOG_INTERACTION", "Intent should be LOG_INTERACTION"
    assert res3.get("requires_confirmation") is False, "Confirmation should be complete"
    
    # Check database: interaction should now be logged!
    db_ints = db.query(InteractionModel).all()
    assert len(db_ints) == 1, f"Database should contain 1 interaction, found {len(db_ints)}"
    int_id = db_ints[0].id
    assert res3.get("interaction_id") == int_id, f"State interaction_id ({res3.get('interaction_id')}) should equal DB ID ({int_id})"
    print(f"PASS: Confirm & Log verified. Inserted Interaction ID: #{int_id}")

    # --------------------------------------------------
    # DEMO SEQUENCE 4: Change sentiment to neutral (Edit latest)
    # --------------------------------------------------
    print("--- DEMO 4: Edit Interaction (Latest context) ---")
    res4 = send_msg("Change the sentiment to neutral")
    assert res4.get("intent") == "EDIT_INTERACTION", "Intent should be EDIT_INTERACTION"
    
    # Check database: sentiment should be Neutral!
    db.expire_all() # Clear SQLAlchemy cache
    updated_int = db.query(InteractionModel).filter(InteractionModel.id == int_id).first()
    assert updated_int.sentiment == "Neutral", f"Sentiment should be 'Neutral', found '{updated_int.sentiment}'"
    print("PASS: Edit Interaction (context preserved) verified. Sentiment updated to Neutral.")

    # --------------------------------------------------
    # DEMO SEQUENCE 5: Schedule a follow-up next week
    # --------------------------------------------------
    print("--- DEMO 5: Schedule Follow-up (Latest context) ---")
    res5 = send_msg("Schedule a follow up next week")
    assert res5.get("intent") == "CREATE_FOLLOWUP", "Intent should be CREATE_FOLLOWUP"
    
    # Check database: followup should be inserted and linked to interaction!
    followups = db.query(FollowUpModel).all()
    assert len(followups) == 1, f"Database should contain 1 followup, found {len(followups)}"
    assert followups[0].interaction_id == int_id, "Follow-up should be linked to the current interaction ID"
    assert followups[0].hcp_id == updated_int.hcp_id, "Follow-up should be linked to the current HCP"
    print(f"PASS: Schedule Follow-up verified. Resolved Date: {followups[0].due_date}")

    # --------------------------------------------------
    # DEMO SEQUENCE 6: Summarize last interaction
    # --------------------------------------------------
    print("--- DEMO 6: Summarize Interaction (Latest context) ---")
    res6 = send_msg("Summarize my last interaction")
    assert res6.get("intent") == "SUMMARIZE_INTERACTION", "Intent should be SUMMARIZE_INTERACTION"
    assert res6.get("tool_result", {}).get("status") == "success", "Summary execution should succeed"
    print("PASS: Summarize Interaction verified.")

    db.close()
    print("\n==================================================")
    print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY! ✅")
    print("==================================================")

if __name__ == "__main__":
    # Load dotenv
    from dotenv import load_dotenv
    load_dotenv()
    # Verify GROQ_API_KEY
    if not os.environ.get("GROQ_API_KEY"):
        print("WARNING: GROQ_API_KEY not found in system environment.")
        # Load from .env
        dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        if os.path.exists(dotenv_path):
            with open(dotenv_path) as f:
                for line in f:
                    if line.startswith("GROQ_API_KEY="):
                        val = line.split("=", 1)[1].strip()
                        os.environ["GROQ_API_KEY"] = val
                        print("Loaded GROQ_API_KEY from backend/.env")
                        
    if not os.environ.get("GROQ_API_KEY"):
        print("ERROR: GROQ_API_KEY is missing. Cannot run agent integration tests.")
        print("Please configure GROQ_API_KEY in backend/.env or export it.")
        sys.exit(1)
        
    run_verification()
