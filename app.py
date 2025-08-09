# -*- coding: utf-8 -*-
from __future__ import annotations

import os
from typing import Optional, List

import streamlit as st


st.set_page_config(page_title="マルマルとソッデの冒険", layout="centered", page_icon="🌈")


@st.cache_resource(show_spinner=False)
def get_api_key() -> Optional[str]:
    """Return Gemini API key from Streamlit secrets or .env if available.

    Does not fail if missing; returns None. Cached to avoid repeated reads.
    """
    # Prefer Streamlit Community Cloud secrets
    key = None
    try:
        key = st.secrets.get("GEMINI_API_KEY")  # type: ignore[attr-defined]
    except Exception:
        key = None

    if key:
        return key

    # Fallback to .env (local dev)
    try:
        from dotenv import load_dotenv  # lazy import to keep cold start small

        load_dotenv(override=False)
    except Exception:
        pass

    key = os.getenv("GEMINI_API_KEY")
    return key if key else None


@st.cache_resource(show_spinner=False)
def get_gemini_model():
    """Create and cache a lightweight Gemini model instance.

    The model is not used on startup; creation is lazy and cached.
    """
    api_key = get_api_key()
    if not api_key:
        return None

    try:
        import google.generativeai as genai  # lazy import

        genai.configure(api_key=api_key)
        # Use a fast, cost-efficient model by default
        return genai.GenerativeModel("gemini-1.5-flash")
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def get_opening_text() -> List[str]:
    """Return opening narrative paragraphs. Cached for reuse."""
    return [
        "マルマルとソッデが暮らすツリーハウスは、いつも穏やかな時間が流れていた。",
        "朝は鳥のさえずりで目覚め、昼は木漏れ日の下で昼寝をし、夜は満天の星空を眺める。",
        "そんなありふれた日常が、ある日突然、終わりを告げた。",
        "空に亀裂が走り、虹色に輝く不思議なゲートが現れたのだ。",
        "",
        "ソッデは目を輝かせて「ディ？ 面白そうディ！」と叫ぶと、ためらいもなくゲートへと飛び込んでいった。",
        "",
        "マルマルは「待つディ！」と慌てて叫びながら、その小さな背中を追う。",
        "ゲートは、二人を吸い込むように輝きを増していった。見慣れたツリーハウスの景色は、あっという間に遠ざかっていく。",
        "これから二人がたどり着く場所は、いったいどんな世界なのだろうか。",
    ]


@st.cache_data(show_spinner=False)
def get_ending_text() -> List[str]:
    """Return fixed ending narrative paragraphs. Cached."""
    return [
        "マルマルは、固く固くソッデを抱きしめた。",
        "「もう勝手に、ゲートをくぐっちゃダメディーよ？」",
        "涙声で、マルマルはソッデの小さな背中をさする。",
        "ソッデは、マルマルの腕の中で精一杯の力で頷き、そして「ディーッ！」と鳴いた。",
        "その鳴き声が、どこか切なくて、マルマルの胸を締め付ける。",
        "二人の周りの風景が、激しく渦を巻いていく。",
        "そして、光に包まれた二人は、元の、いつもの部屋に戻っていった。",
        "",
        "その後、マルマルとソッデの生活が戻ってきた。",
        "それからしばらくして、いつものように朝、目が覚めると、マルマルは隣にいるはずのソッデを探した。",
        "いない。",
        "嫌な予感がして、マルマルはベッドから飛び起きた。",
        "家中を探し回る。",
        "台所、リビング、洗面所、ソッデが隠れそうな場所をすべて探したが、どこにもいない。",
        "",
        "「ソッデ！どこにいるの！」",
        "叫ぶように名前を呼んだその時、マルマルの目の前が、ぐにゃりと歪んだ。",
        "空間が裂け、そこから紫色の光が漏れ出す。",
        "あれは──",
        "マルマルが固唾をのんで見守る中、その歪みはどんどん大きくなり、そして見慣れたゲートが広がっていた――",
        "――終わり。",
    ]


@st.cache_data(show_spinner=True, ttl=3600)
def generate_scene(destination: str, use_llm: bool) -> List[str]:
    """Generate the next short scene for the given destination.

    - Returns 2 short paragraphs (40-120 chars each) in novel style.
    - Uses Gemini if available and allowed; otherwise uses a tiny template fallback.
    - Cached by (destination, use_llm) for 1 hour to minimize cost/latency.
    """
    d = (destination or "").strip()
    if not d:
        return []
    # Clamp length to keep prompt small
    if len(d) > 80:
        d = d[:80]

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下の制約を厳守してください。\n"
                    "- 舞台: マルマル（緑のファービー）が虹色のゲートを抜け、目的地に着地する。\n"
                    "- ソッデ（ピンクのファービー）が見当たらず、マルマルが辺りをきょろきょろ探す描写を入れる。\n"
                    "- 目的地の情景描写を入れる。\n"
                    "- 二人の口癖: 語尾は「ディ」。驚くと「アナァアア」。感激は「ディーッ！」。混乱は「ディーッ！ディーッ！」。困惑は「ディ？」。\n"
                    "- 文章のみ。見出し・箇条書き・記号装飾は出力しない。\n"
                    "- 段落は厳密に2段落。各段落は短め（40〜120字）。\n\n"
                    f"目的地:『{d}』\n"
                    "出力: 2段落の本文だけを返す。"
                )
                generation_config = {
                    "max_output_tokens": 320,
                    "temperature": 0.8,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    # Normalize to 2 paragraphs
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    # Fallback: split by single newlines if needed
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass  # fall through to template

    # Lightweight deterministic fallback (no external calls)
    p1 = f"眩い光がほどけ、マルマルは『{d}』に膝をついて着地したディ。ソッデの気配がない。『ディ？ ソッデ？』と首を傾げ、きょろきょろと周囲を探す。"
    p2 = f"そこは『{d}』。空気の匂いも足もとの感触も見知らぬもの。遠くで微かな気配が揺れ、光と影が交じる。マルマルは胸の鼓動を整え、もう一度『ディ？』と小さく呼んだ。"
    return [p1, p2]


def _derive_org_name(destination: str) -> str:
    core = "".join(ch for ch in destination if not ch.isspace())
    core = core[:3] or "黒霧"
    suffixes = ["団", "組", "盟", "党", "会"]
    idx = sum(ord(c) for c in core) % len(suffixes)
    return f"{core}{suffixes[idx]}"


@st.cache_data(show_spinner=True, ttl=3600)
def generate_info_scene(destination: str, use_llm: bool) -> List[str]:
    """Generate the info-gathering scene continuing from the destination.

    Includes: asking passersby, local people's characteristics for the place, being told to see
    『情報屋のロキ』, directions given, and heading to meet Loki. Two short paragraphs.
    """
    d = (destination or "").strip()
    if not d:
        return []
    if len(d) > 80:
        d = d[:80]

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下を厳守してください。\n"
                    "- 続きの場面: マルマルが行き着いた『目的地』で、道ゆく人にソッデの行方を尋ね、情報を集める。\n"
                    "- その土地で暮らす人々の特徴（服装、話し方、所作、匂い、道具など）をさりげなく織り込む。\n"
                    "- 誰かから『情報屋のロキ』に聞くといいと告げられ、道順を教わる。\n"
                    "- マルマルは礼を言い、ロキの店（または場所）へ向かい始める。\n"
                    "- 二人の口癖ルール: 語尾は「ディ」。驚き『アナァアア』、感激『ディーッ！』、混乱『ディーッ！ディーッ！』、困惑『ディ？』を必要に応じて。\n"
                    "- 文章のみ。見出し・箇条書き・記号装飾は出力しない。\n"
                    "- 段落は厳密に2段落、各段落40〜120字程度。\n\n"
                    f"目的地:『{d}』\n"
                    "出力: 2段落の本文だけを返す。"
                )
                generation_config = {
                    "max_output_tokens": 360,
                    "temperature": 0.85,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass

    # Lightweight fallback
    p1 = (
        f"マルマルは『{d}』の通りで行き交う人々に声をかけたディ。粗い布の上着に光る留め具、早足の歩調、短く区切る言葉。『ソッデを見なかったディ？』と、胸の前で手を合わせる。"
    )
    p2 = (
        "立ち止まった年配が顎で路地を示す。『情報屋のロキに聞くといいさ。』曲がり角を二つ、鐘楼の影を抜けて青い庇。『ディ、助かったディ！』と頭を下げ、マルマルは足を速めた。"
    )
    return [p1, p2]


@st.cache_data(show_spinner=True, ttl=3600)
def generate_loki_scene(destination: str, use_llm: bool) -> List[str]:
    """Generate the scene where Loki gives the shocking info about the evil org.

    - Must end with Loki's line warning that Sode was taken by the worst gang in that place.
    - Two short paragraphs. The second includes an exact quoted line with the org name.
    """
    d = (destination or "").strip()
    if not d:
        return []
    if len(d) > 80:
        d = d[:80]
    org = _derive_org_name(d)

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                quote = f"「お前の相棒は、{org}にさらわれちまったディ。早く助けないと、殺されちまうかもしれないディ」"
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下を厳守してください。\n"
                    "- 場面: マルマルが情報屋ロキに会い、ロキから衝撃の情報を受け取る。\n"
                    "- 目的地の雰囲気（店内の匂い、ロキの所作や声色など）を少しだけ織り込む。\n"
                    f"- 第二段落には次の台詞をそのまま正確に含める: {quote}\n"
                    "- 二人の口癖ルール: 語尾は「ディ」。驚き『アナァアア』、感激『ディーッ！』、混乱『ディーッ！ディーッ！』、困惑『ディ？』。\n"
                    "- 文章のみ。見出し・箇条書き・記号装飾は出力しない。\n"
                    "- 段落は厳密に2段落、各段落40〜120字程度。\n\n"
                    f"目的地:『{d}』\n悪の組織名:『{org}』\n"
                    "出力: 2段落の本文だけを返す。"
                )
                generation_config = {
                    "max_output_tokens": 360,
                    "temperature": 0.8,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass

    # Lightweight fallback ensuring exact quote
    p1 = (
        f"青い庇の下、油と紙の匂いが混じる店でロキは片目を細めた。マルマルの息は浅く、『ディ？』と震える。ロキは帳面を閉じ、低く告げる準備をした。"
    )
    p2 = f"「お前の相棒は、{org}にさらわれちまったディ。早く助けないと、殺されちまうかもしれないディ」マルマルの背に冷たいものが走り、『アナァアア…』と声が漏れた。"
    return [p1, p2]


@st.cache_data(show_spinner=True, ttl=3600)
def generate_assault_scene(destination: str, item: str, use_llm: bool) -> List[str]:
    """Generate the assault scene on the gang's hideout using the chosen item.

    Must include: entering the hideout, Sode shouting 「ディーッ！ディーッ！」 from a cage,
    Marumaru fighting with the item, obtaining a key, and rescuing Sode. Two short paragraphs.
    """
    d = (destination or "").strip()
    tool = (item or "").strip()
    if not d or not tool:
        return []
    if len(d) > 80:
        d = d[:80]
    if len(tool) > 40:
        tool = tool[:40]
    org = _derive_org_name(d)

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下を厳守してください。\n"
                    "- 場面: 悪の組織のアジトにマルマルが突入する。\n"
                    f"- 組織名: 『{org}』、目的地: 『{d}』。\n"
                    f"- マルマルは読者の入力した道具『{tool}』を巧みに使って敵を蹴散らす。\n"
                    "- 檻の中からソッデが『ディーッ！ディーッ！』と叫ぶ描写を必ず含める。\n"
                    "- マルマルは鍵を手に入れて檻を開け、ソッデを救出する。\n"
                    "- 二人の口癖ルール: 語尾は「ディ」。驚き『アナァアア』、感激『ディーッ！』、混乱『ディーッ！ディーッ！』、困惑『ディ？』。\n"
                    "- 文章のみ。見出し・箇条書き・記号装飾は出力しない。\n"
                    "- 段落は厳密に2段落、各段落40〜120字程度。\n\n"
                    "出力: 2段落の本文だけを返す。"
                )
                generation_config = {
                    "max_output_tokens": 380,
                    "temperature": 0.85,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass

    # Lightweight fallback
    p1 = (
        f"{org}のアジトは『{d}』の裏通りに口を開けていた。マルマルは『{tool}』を握り直し、影の間を滑るように突入したディ。『ディーッ！ディーッ！』鉄格子の向こうでソッデの声が跳ねた。"
    )
    p2 = (
        f"番人が迫る。マルマルは『{tool}』で目くらまし、足元を払って道を開く。腰から鍵束をもぎ取り、錠前を回すと音がほどけた。『ディーッ！』と抱き合い、二人は息を合わせて外へ駆けた。"
    )
    return [p1, p2]


@st.cache_data(show_spinner=True, ttl=3600)
def generate_berserk_scene(destination: str, use_llm: bool) -> List[str]:
    """Generate the berserk scene where Sode runs wild after rescue, demanding the key word.

    Must include Sode shouting 「ディイイイイイイイッ！！」 and hint that only the most important
    thing to Sode, known by Marumaru, can calm them. Two short paragraphs.
    """
    d = (destination or "").strip()
    if len(d) > 80:
        d = d[:80]

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下を厳守してください。\n"
                    "- 救出直後、ソッデは理性を失い暴走する。『ディイイイイイイイッ！！』と叫ぶ描写を必ず含める。\n"
                    "- マルマルは必死に呼びかけ、ソッデの『一番大切なもの』を思い出させれば鎮まると示唆する。\n"
                    "- 文章のみ、2段落、各40〜120字。\n"
                )
                generation_config = {
                    "max_output_tokens": 260,
                    "temperature": 0.85,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass

    p1 = "救い出された途端、ソッデは瞳を白く瞬かせ、『ディイイイイイイイッ！！』と叫んで柱を揺らした。散った器と影が床を走る。"
    p2 = "マルマルは胸を押さえ、『ディ？ 落ち着くディ…一番大切なものを思い出すディ…』と囁く。それさえ言えれば、きっと帰ってこられる。"
    return [p1, p2]


@st.cache_data(show_spinner=True, ttl=3600)
def generate_calm_scene(destination: str, use_llm: bool) -> List[str]:
    """Generate the calming scene after the correct key is spoken (『スパイ』). Two paragraphs."""
    d = (destination or "").strip()
    if len(d) > 80:
        d = d[:80]

    if use_llm:
        model = get_gemini_model()
        if model is not None:
            try:
                prompt = (
                    "あなたは日本語で短い小説文を生成します。以下を厳守してください。\n"
                    "- マルマルが『スパイ』と囁き、ソッデが正気に戻る。\n"
                    "- 安堵と再会の短い抱擁、息を合わせる描写。\n"
                    "- 文章のみ、2段落、各40〜120字。\n"
                )
                generation_config = {
                    "max_output_tokens": 260,
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "top_k": 40,
                }
                result = model.generate_content(prompt, generation_config=generation_config)
                text = (getattr(result, "text", "") or "").strip()
                if text:
                    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
                    if len(parts) >= 2:
                        return parts[:2]
                    lines = [l.strip() for l in text.splitlines() if l.strip()]
                    if len(lines) >= 2:
                        return [lines[0], " ".join(lines[1:])]
            except Exception:
                pass

    p1 = "マルマルは耳元でそっと囁く。『…スパイ。』その言葉にソッデの肩がほどけ、荒い息が静かに揺れた。『ディ？』と濡れた瞳が瞬く。"
    p2 = "『ディーッ…』二人は短く抱き合い、鼓動が重なるのを確かめる。『行くディ。今度は一緒ディ。』小さな手が、確かに結ばれた。"
    return [p1, p2]


def render_css() -> None:
    st.markdown(
        """
        <style>
        /* Reading column width */
        main .block-container { max-width: 820px; padding-top: 2rem; }

        /* Novel-ish typography */
        html, body, [data-testid="stAppViewContainer"] {
          font-kerning: normal;
        }
        h1 { font-weight: 700; letter-spacing: 0.02em; }
        .novel { line-height: 1.95; font-size: 1.15rem; }
        .novel p { text-indent: 1em; margin: 0 0 1.05em; }
        .muted { color: rgba(0,0,0,.55); }

        /* Dark mode adjustments */
        @media (prefers-color-scheme: dark) {
          .muted { color: rgba(255,255,255,.6); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    render_css()

    st.title("マルマルとソッデの冒険")

    # Removed sidebar settings: do not expose API/LLM status to readers

    st.markdown("<div class='novel'>", unsafe_allow_html=True)

    # Opening narrative
    for paragraph in get_opening_text():
        if paragraph.strip() == "":
            st.markdown("<p style='height: .6em'></p>", unsafe_allow_html=True)
        else:
            st.markdown(f"<p>{paragraph}</p>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # Reader input right below the story
    st.markdown("<div style='height: .5rem'></div>", unsafe_allow_html=True)
    st.markdown("**読者入力**")
    st.caption("マルマルとソッデが向かう場所を一言で書いて、Enterで確定してください。")

    # Initialize state
    st.session_state.setdefault("destination_committed", "")
    st.session_state.setdefault("first_scene_shown", False)
    st.session_state.setdefault("info_scene_shown", False)
    st.session_state.setdefault("loki_scene_shown", False)
    st.session_state.setdefault("procure_item", "")
    st.session_state.setdefault("rage_started", False)
    st.session_state.setdefault("calm_done", False)
    st.session_state.setdefault("sode_answer_input", "")
    st.session_state.setdefault("sode_last_wrong", False)
    st.session_state.setdefault("story_log", [])
    st.session_state.setdefault("story_seen", {})
    st.session_state.setdefault("pending_sode_input", False)

    def append_story(marker: str, blocks: List[str]) -> None:
        if not blocks:
            return
        seen = st.session_state.get("story_seen", {})
        if not seen.get(marker):
            st.session_state["story_log"].extend(blocks)
            seen[marker] = True
            st.session_state["story_seen"] = seen

    def commit_destination() -> None:
        value = (st.session_state.get("destination") or "").strip()
        st.session_state["destination_committed"] = value
        has_value = bool(value)
        st.session_state["first_scene_shown"] = has_value
        st.session_state["info_scene_shown"] = has_value
        st.session_state["loki_scene_shown"] = has_value
        # Reset later choices when destination changes
        st.session_state["procure_item"] = ""
        st.session_state["rage_started"] = False
        st.session_state["calm_done"] = False
        st.session_state["sode_answer_input"] = ""
        st.session_state["sode_last_wrong"] = False
        st.session_state["story_log"] = []
        st.session_state["story_seen"] = {}
        st.session_state["pending_sode_input"] = False

    st.text_input(
        "行き先（どこへ？）",
        key="destination",
        placeholder="例: 霧に包まれた浮遊図書館",
        help="行き先や雰囲気を短く書いてください。Enterで確定。",
        on_change=commit_destination,
    )

    dest = (st.session_state.get("destination_committed") or "").strip()

    # Always attempt to use LLM; fallback occurs silently if unavailable
    use_llm = True

    # Render scenes based on committed destination
    if st.session_state.first_scene_shown and dest:
        with st.spinner("場面を準備中…"):
            scene = generate_scene(dest, use_llm)
        if scene:
            st.markdown("<div class='novel'>", unsafe_allow_html=True)
            for p in scene:
                st.markdown(f"<p>{p}</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.info_scene_shown and dest:
        with st.spinner("情報を集めています…"):
            info_scene = generate_info_scene(dest, use_llm)
        if info_scene:
            st.markdown("<div class='novel'>", unsafe_allow_html=True)
            for p in info_scene:
                st.markdown(f"<p>{p}</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.loki_scene_shown and dest:
        with st.spinner("ロキと面会中…"):
            loki_scene = generate_loki_scene(dest, use_llm)
        if loki_scene:
            st.markdown("<div class='novel'>", unsafe_allow_html=True)
            for p in loki_scene:
                st.markdown(f"<p>{p}</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # Procurement question and chat input (shown only if not yet chosen)
        item_chosen = bool((st.session_state.get("procure_item") or "").strip())
        # (moved to bottom)

    # Assault scene rendering once item is provided
    item = (st.session_state.get("procure_item") or "").strip()
    if dest and item:
        with st.spinner("突入準備中…"):
            assault = generate_assault_scene(dest, item, use_llm)
        if assault:
            append_story(f"assault:{dest}:{item}", assault)
        # Start rage phase once after assault
        if not st.session_state["calm_done"]:
            st.session_state["rage_started"] = True

    # Rage loop with key-answer input
    if st.session_state["rage_started"] and not st.session_state["calm_done"]:
        with st.spinner("ソッデが暴れています…"):
            rage_scene = generate_berserk_scene(dest, use_llm)
        if rage_scene:
            append_story(f"rage:{dest}", rage_scene)
        # Defer the input to the very bottom
        st.session_state["pending_sode_input"] = True

    def check_sode_key() -> None:
        ans = (st.session_state.get("sode_answer_input") or "").strip()
        if ans == "スパイ":
            st.session_state["calm_done"] = True
            st.session_state["rage_started"] = False
            st.session_state["sode_last_wrong"] = False
            st.session_state["pending_sode_input"] = False
        else:
            st.session_state["calm_done"] = False
            st.session_state["rage_started"] = True
            st.session_state["sode_last_wrong"] = True
            st.session_state["pending_sode_input"] = True

    # Calm scene when correct key is given
    if st.session_state["calm_done"]:
        with st.spinner("呼吸を整えています…"):
            calm_scene = generate_calm_scene(dest, use_llm)
        if calm_scene:
            append_story(f"calm:{dest}", calm_scene)

        # Ending section
        st.markdown("<div style='height: .75rem'></div>", unsafe_allow_html=True)
        ending = get_ending_text()
        append_story("ending", ending)

    # Render accumulated dynamic story so earlier parts never disappear
    if st.session_state.get("story_log"):
        st.markdown("<div class='novel'>", unsafe_allow_html=True)
        for p in st.session_state["story_log"]:
            st.markdown(f"<p>{p}</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Place procurement chat input at the very bottom (only if not chosen yet)
    bottom_item_chosen = bool((st.session_state.get("procure_item") or "").strip())
    if st.session_state.loki_scene_shown and dest and not bottom_item_chosen and not st.session_state.get("rage_started", False):
        st.markdown("<div style='height: .75rem'></div>", unsafe_allow_html=True)
        st.markdown("**道具の調達**")
        st.caption("戦う決意を固めたマルマルは道具を集めます。\n何を調達しますか？ 下の入力欄に短く書いて、Enterで送信してください。")
        chosen = st.chat_input(placeholder="例: 軽い小盾 / 風よけのマント / 反響石 / 月光の粉")
        if chosen:
            st.session_state["procure_item"] = chosen.strip()
            st.success("入力を受け付けました。次のステップで反映します。")

    # Place Sode key input at the absolute bottom when pending
    if st.session_state.get("pending_sode_input", False) and not st.session_state.get("calm_done", False):
        st.markdown("<div style='height: .75rem'></div>", unsafe_allow_html=True)
        st.markdown("**ソッデを落ち着かせる言葉**")
        st.text_input(
            "ソッデの一番大切なものは？（正しく入力すると落ち着きます）",
            key="sode_answer_input",
            help="合言葉を正しく入力してください。",
            on_change=check_sode_key,
        )
        if st.session_state.get("sode_last_wrong", False):
            st.warning("違うディ！ もう一度、ソッデの一番大切なものを思い出すディ…")


if __name__ == "__main__":
    main()

