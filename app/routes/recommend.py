from fastapi import APIRouter, Query
from fuzzywuzzy import process
from rapidfuzz import process
from app.schemas.recommend_schemas import PhoneOut
from app.utils.hybrid_loader import cbf_similarity_weighted, models_df, svd_model, normalize_price
import numpy as np
import random

router = APIRouter(prefix="/recommend", tags=["Recommendation"])

# Helper: formatted message
def format_message(phone: dict, score: float = None) -> str:
    price_usd = normalize_price(phone)
    rating_val = round(float(phone.get('Rating', 0)), 2)
    msg = (
        f"\n Waxaan kuu haynaa xulashada ugu fiican!"
        f"\n Brand: {phone.get('Brand', '')}"
        f"\n Model: {phone.get('Model', '')}"
        f"\n RAM: {phone.get('Memory', '')}"
        f"\n Storage: {phone.get('Storage', '')}"
        f"\n Rating: {rating_val}"
        f"\n Price: ${price_usd}"
    )
    if score is not None:
        msg += f"\n✅ Isku ekaanshaha: {round(score, 3)}"
    return msg

def get_phone_index_by_model(model_name, models_df):
    all_models = models_df["Model"].str.lower().str.strip().tolist()
    model_lower = model_name.strip().lower()
    matched_model, score, _ = process.extractOne(model_lower, all_models)
    if score < 70:
        return None
    indices = models_df[models_df["Model"].str.lower().str.strip() == matched_model].index
    if len(indices) == 0:
        return None
    return indices[0]

# --- Endpoint: 25 random phones (new arrivals)
@router.get("/phones", response_model=list[PhoneOut])
def get_all_phones(limit: int = 25):
    try:
        df = models_df.copy()
        df = df.dropna(subset=["Image_URL"])
        df = df[~df["Image_URL"].astype(str).str.lower().isin(
            ["", "nan", "none", "placeholder", "logo", "?"]
        )]
        sample = df.sample(n=min(limit, len(df)), random_state=random.randint(1, 9999))

        phones = []
        for _, row in sample.iterrows():
            price_usd = normalize_price(row)
            rating_val = round(float(row.get("Rating", 0)), 2)
            phones.append({
                "Brand": row.get("Brand", ""),
                "Model": row.get("Model", ""),
                "RAM": str(row.get("Memory", "")),
                "Storage": str(row.get("Storage", "")),
                "Rating": rating_val,
                "Price": price_usd,
                "Image_URL": row.get("Image_URL", ""),
                "similarity": None,
                "formatted_message": format_message(row)
            })
        return phones
    except Exception as e:
        print("❌ Error in /phones:", e)
        return []

# --- Endpoint: Recommendations (CBF only)
@router.get("/card", response_model=list)
def get_recommendations_card(model: str = Query(..., description="Phone model"), top_n: int = 6):
    try:
        model_lower = model.lower().strip()
        all_models = models_df["Model"].str.lower().str.strip().tolist()
        result = process.extractOne(model_lower, all_models)
        if result is None:
            return []
        matched_model = result[0]
        score = result[1]
        if score < 70:
            return []
        indices = models_df[models_df["Model"].str.lower().str.strip() == matched_model].index
        if len(indices) == 0:
            return []
        index = indices[0]
        scores = list(enumerate(cbf_similarity_weighted[index]))
        scores = sorted(scores, key=lambda x: x[1], reverse=True)

        recs, seen = [], set()
        for idx, sim in scores:
            phone = models_df.iloc[idx]
            mdl = phone.get("Model", "").lower().strip()
            if mdl in seen:
                continue

            img = phone.get("Image_URL", "")
            if not isinstance(img, str) or img.strip().lower() in ["", "nan", "none", "placeholder", "logo", "?"]:
                continue

            price_usd = normalize_price(phone)
            rating_val = round(float(phone.get("Rating", 0)), 2)

            recs.append({
                "Brand": phone.get("Brand", ""),
                "Model": phone.get("Model", ""),
                "RAM": str(phone.get("Memory", "")),
                "Storage": str(phone.get("Storage", "")),
                "Rating": rating_val,
                "Price": price_usd,
                "Image_URL": img,
                "similarity": round(sim, 4),
                "formatted_message": format_message(phone, sim)
            })
            seen.add(mdl)
            if len(recs) >= top_n:
                break
        return recs
    except Exception as e:
        print("❌ Error in /card:", e)
        return []

# --- Endpoint: Single phone details
@router.get("/one", response_model=PhoneOut)
def get_phone_details(model: str = Query(..., description="Phone model")):
    try:
        model_lower = model.lower().strip()
        df = models_df.copy()
        df["model_lower"] = df["Model"].str.lower().str.strip()

        if model_lower not in df["model_lower"].values:
            return {}

        row = df[df["model_lower"] == model_lower].iloc[0]
        price_usd = normalize_price(row)
        rating_val = round(float(row.get("Rating", 0)), 2)
        return {
            "Brand": row.get("Brand", ""),
            "Model": row.get("Model", ""),
            "RAM": str(row.get("Memory", "")),
            "Storage": str(row.get("Storage", "")),
            "Rating": rating_val,
            "Price": price_usd,
            "Image_URL": row.get("Image_URL", ""),
            "similarity": None,
            "formatted_message": format_message(row)
        }
    except Exception as e:
        print("❌ Error in /one:", e)
        return {}

# --- Endpoint: Hybrid recommendations (CBF 95%, CF 5%) ---
@router.get("/likeYou", response_model=list[PhoneOut])
def get_like_you():
    """
    Hybrid recommendations (95% CBF, 5% CF) with max 2 per brand.
    Always returns 6 random fresh recommendations.
    """
    try:
        user_id = 4300
        phone_index = 90
        top_n, cbf_w, cf_w, max_brand = 6, 0.95, 0.05, 2

        matrix_len = cbf_similarity_weighted.shape[0]
        df_aligned = models_df.iloc[:matrix_len].reset_index(drop=True)

        if phone_index < 0 or phone_index >= matrix_len:
            phone_index = 0

        cbf_scores = cbf_similarity_weighted[phone_index]

        cf_scores = []
        for _, phone in df_aligned.iterrows():
            try:
                pred = svd_model.predict(user_id, phone['Phone_ID']).est
            except:
                pred = 0.0
            cf_scores.append(pred)
        cf_scores = np.array(cf_scores)

        cbf_scores = (cbf_scores - cbf_scores.min()) / (cbf_scores.max() - cbf_scores.min() + 1e-9)
        cf_scores = (cf_scores - cf_scores.min()) / (cf_scores.max() - cf_scores.min() + 1e-9)

        hybrid_scores = cbf_w * cbf_scores + cf_w * cf_scores
        ranked_indices = np.argsort(-hybrid_scores)
        np.random.shuffle(ranked_indices)  # random results

        recs, brands, seen = [], {}, set()
        for idx in ranked_indices:
            phone = df_aligned.iloc[idx]
            brand, model = phone['Brand'], phone['Model']

            if model in seen:
                continue
            if brands.get(brand, 0) >= max_brand:
                continue

            price_val = normalize_price(phone)
            score_val = round(float(hybrid_scores[idx]), 3)
            rating_val = round(float(phone.get('Rating', 0)), 2)

            recs.append({
                "Brand": brand,
                "Model": model,
                "RAM": str(phone['Memory']),
                "Storage": str(phone['Storage']),
                "Rating": rating_val,
                "Price": price_val,
                "Image_URL": str(phone['Image_URL']),
                "Hybrid_Score": score_val,
                "similarity": score_val,
                "formatted_message": (
                    f"Waxaan kuu haynaa xulashada ugu fiican!\n"
                    f"Brand: {brand}\nModel: {model}\n"
                    f"RAM: {phone['Memory']}GB\nStorage: {phone['Storage']}GB\n"
                    f"Qiimaha: ${price_val}\nHybrid Score: {score_val}"
                )
            })
            seen.add(model)
            brands[brand] = brands.get(brand, 0) + 1

            if len(recs) >= top_n:
                break

        return recs
    except Exception as e:
        print("❌ Error in /likeYou:", e)
        return []
