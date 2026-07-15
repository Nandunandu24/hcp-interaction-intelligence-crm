from typing import List, Dict, Any
from langchain_core.tools import tool
from app.services.llm_service import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

@tool
def summarize_interaction(
    hcp_name: str,
    interaction_type: str = "Meeting",
    topics_discussed: str = "",
    sentiment: str = "Neutral",
    materials_shared: List[str] = [],
    samples_distributed: List[Dict[str, Any]] = [],
    outcomes: str = "",
    follow_up_actions: str = ""
) -> str:
    """
    Generate a concise sales interaction summary using the Groq LLM.
    """
    hcp_name = hcp_name or "the HCP"
    topics = topics_discussed or "No specific topics discussed"
    materials_str = ", ".join(materials_shared) if materials_shared else "None"
    
    samples_str = "None"
    if samples_distributed:
        samples_str = ", ".join([f"{s.get('name')} (qty: {s.get('quantity')})" for s in samples_distributed if s.get('name')])

    default_summary = (
        f"Conducted a {interaction_type.lower()} with {hcp_name}. "
        f"Discussed: {topics}. Sentiment was {sentiment.lower()}. "
        f"Materials shared: {materials_str}. Samples distributed: {samples_str}. "
        f"Outcomes: {outcomes}. Follow-up: {follow_up_actions}."
    )

    try:
        llm = get_llm(temperature=0.3)
        prompt = ChatPromptTemplate.from_messages([
            ("system", (
                "You are an expert sales assistant in life sciences. "
                "Your job is to generate a concise, executive sales summary based on the provided interaction details. "
                "The summary should be professional, brief (2-3 sentences), and highlight key discussions, HCP interest, "
                "sentiment, shared materials/samples, and the agreed next action. Do not add extra fluff."
            )),
            ("user", (
                "Generate a summary for this interaction:\n"
                "HCP: {hcp_name}\n"
                "Interaction Type: {interaction_type}\n"
                "Topics Discussed: {topics}\n"
                "Sentiment: {sentiment}\n"
                "Materials Shared: {materials_str}\n"
                "Samples Distributed: {samples_str}\n"
                "Outcomes: {outcomes}\n"
                "Follow-up: {follow_up_actions}"
            ))
        ])

        chain = prompt | llm | StrOutputParser()
        summary = chain.invoke({
            "hcp_name": hcp_name,
            "interaction_type": interaction_type,
            "topics": topics,
            "sentiment": sentiment,
            "materials_str": materials_str,
            "samples_str": samples_str,
            "outcomes": outcomes,
            "follow_up_actions": follow_up_actions
        })
        return summary.strip()
    except Exception as e:
        return f"{default_summary} (LLM summary unavailable: {str(e)})"
