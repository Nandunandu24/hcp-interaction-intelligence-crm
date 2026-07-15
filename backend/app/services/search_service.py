import math
import re
import json
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.hcp import HCP as HCPModel
from app.models.interaction import Interaction as InteractionModel
from app.models.followup import FollowUp as FollowUpModel
from app.services.llm_service import get_llm

def tokenize(text: str) -> List[str]:
    """Tokenize and normalize text to lowercase alphanumeric words."""
    if not text:
        return []
    return re.findall(r'[a-z0-9]+', text.lower())

def search_hcps_hybrid(query: str, db: Session) -> List[HCPModel]:
    """
    Find Healthcare Professionals using a Hybrid Search:
    1. Lexical BM25 ranking (term overlap, DF, IDF)
    2. LLM-based semantic scoring (understanding synonyms like 'heart doctor' -> Cardiology)
    """
    all_hcps = db.query(HCPModel).all()
    if not all_hcps:
        return []
        
    query_tokens = tokenize(query)
    if not query_tokens:
        return []
        
    # --- 1. LOCAL BM25 Lexical Matcher ---
    docs = []
    for hcp in all_hcps:
        # Create a document combining all HCP search fields
        doc_text = f"{hcp.hcp_code} {hcp.name} {hcp.specialty} {hcp.organization}"
        docs.append((hcp, tokenize(doc_text)))
        
    N = len(docs)
    avgdl = sum(len(d[1]) for d in docs) / N
    k1 = 1.5
    b = 0.75
    
    # Calculate Document Frequency (DF)
    df = {}
    for term in query_tokens:
        df[term] = sum(1 for d in docs if term in d[1])
        
    # Calculate Inverse Document Frequency (IDF)
    idf = {}
    for term, df_val in df.items():
        idf[term] = math.log((N - df_val + 0.5) / (df_val + 0.5) + 1.0)
        
    bm25_scores = {}
    for hcp, doc_tokens in docs:
        score = 0.0
        doc_len = len(doc_tokens)
        for term in query_tokens:
            tf = doc_tokens.count(term)
            if tf > 0:
                numerator = tf * (k1 + 1)
                denominator = tf + k1 * (1 - b + b * (doc_len / avgdl))
                score += idf[term] * (numerator / denominator)
        bm25_scores[hcp.id] = score
        
    # --- 2. SEMANTIC SEARCH via LLM ---
    semantic_scores = {}
    try:
        # Format HCP details for the LLM prompt
        hcp_list_str = "\n".join([
            f"ID: {hcp.id} | Code: {hcp.hcp_code} | Name: {hcp.name} | Specialty: {hcp.specialty} | Org: {hcp.organization}"
            for hcp in all_hcps
        ])
        
        prompt = (
            "You are a semantic search ranker for Healthcare Professionals (HCPs).\n"
            f"User Query: \"{query}\"\n\n"
            "List of HCPs:\n"
            f"{hcp_list_str}\n\n"
            "Evaluate the semantic relevance of each HCP to the user query.\n"
            "Return a JSON object containing relevance scores between 0.0 (not relevant) and 1.0 (highly relevant) for each HCP ID.\n"
            "Format: {\"HCP_ID\": score}\n"
            "Example: {\"1\": 0.95, \"2\": 0.1}\n"
            "Do not return markdown, prefix, or suffix. Only return the raw JSON."
        )
        
        llm = get_llm(temperature=0.0)
        messages = [
            ("system", "You are a precise semantic scoring search assistant. Return JSON only."),
            ("user", prompt)
        ]
        response = llm.invoke(messages)
        
        # Parse JSON response
        content_str = response.content.strip()
        match = re.search(r"(\{.*?\})", content_str, re.DOTALL)
        if match:
            parsed_scores = json.loads(match.group(1))
            for k, v in parsed_scores.items():
                try:
                    semantic_scores[int(k)] = float(v)
                except ValueError:
                    pass
    except Exception as e:
        print(f"Semantic scoring failed: {e}")
        
    # --- 3. COMBINE SCORES & BOOST KEYWORDS ---
    combined = []
    for hcp in all_hcps:
        bm25_score = bm25_scores.get(hcp.id, 0.0)
        sem_score = semantic_scores.get(hcp.id, 0.0)
        
        # Exact keyword boosts
        boost = 0.0
        for token in query_tokens:
            if token == hcp.hcp_code.lower():
                boost += 3.0
            if token == hcp.specialty.lower() or token in hcp.name.lower():
                boost += 1.5
                
        # Total combined score
        total_score = bm25_score + (sem_score * 3.0) + boost
        combined.append((hcp, total_score))
        
    # Sort HCPs by total score descending
    combined.sort(key=lambda x: x[1], reverse=True)
    
    # Filter results with relative threshold
    results = []
    if combined:
        max_score = combined[0][1]
        for hcp, score in combined:
            # Only include if score is at least 35% of the max score AND meets a baseline
            if score > 0.2 and (max_score == 0 or (score / max_score) >= 0.35):
                results.append(hcp)
            
    return results
