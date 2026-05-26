from langchain_core.messages import HumanMessage, RemoveMessage

# Import tools from separate utility files
from tradingagents.agents.utils.core_stock_tools import (
    get_stock_data
)
from tradingagents.agents.utils.technical_indicators_tools import (
    get_indicators
)
from tradingagents.agents.utils.fundamental_data_tools import (
    get_fundamentals,
    get_balance_sheet,
    get_cashflow,
    get_income_statement
)
from tradingagents.agents.utils.news_data_tools import (
    get_news,
    get_insider_transactions,
    get_global_news
)
from tradingagents.agents.utils.signal_data_tools import (
    get_profit_forecast,
    get_hot_stocks,
    get_northbound_flow,
    get_concept_blocks,
    get_fund_flow,
    get_dragon_tiger_board,
    get_lockup_expiry,
    get_industry_comparison,
)


def get_language_instruction() -> str:
    """Return a prompt instruction for the configured output language.

    Returns empty string when English (default), so no extra tokens are used.
    Applied to every user-visible report, debate, and decision artifact.
    """
    from tradingagents.dataflows.config import get_config
    lang = get_config().get("output_language", "English")
    if lang.strip().lower() == "english":
        return ""
    if lang.strip().lower() in {"chinese", "zh", "zh-cn", "中文", "简体中文"}:
        return (
            "\n\nLanguage requirement: Write the entire user-visible response in Simplified Chinese. "
            "Do not use English section headings, English narrative paragraphs, or English labels. "
            "Only keep unavoidable market or technical terms in English when they are standard usage "
            "(for example ticker symbols, ETF, EPS, PE, MACD, RSI, KDJ, T+1, Buy/Hold/Sell rating tokens, "
            "API/tool names, and model names). Translate headings such as Investment Plan, Core View, "
            "Position Management, Rating, Recommendation, Executive Summary, and Strategic Actions into Chinese."
        )
    return f"\n\nLanguage requirement: Write the entire user-visible response in {lang}."


def get_localized_role_label(english_label: str) -> str:
    """Return a user-visible role label consistent with the configured language."""
    from tradingagents.dataflows.config import get_config
    lang = get_config().get("output_language", "English")
    if lang.strip().lower() not in {"chinese", "zh", "zh-cn", "中文", "简体中文"}:
        return english_label
    return {
        "Bull Analyst": "多方分析师",
        "Bear Analyst": "空方分析师",
        "Aggressive Analyst": "激进风控分析师",
        "Conservative Analyst": "保守风控分析师",
        "Neutral Analyst": "中性风控分析师",
    }.get(english_label, english_label)


def build_instrument_context(ticker: str) -> str:
    """Describe the exact instrument so agents preserve exchange-qualified tickers."""
    return (
        f"The instrument to analyze is `{ticker}`. "
        "Use this exact ticker in every tool call, report, and recommendation, "
        "preserving any exchange suffix (e.g. `.TO`, `.L`, `.HK`, `.T`)."
    )

def create_msg_delete():
    def delete_messages(state):
        """Clear messages and add placeholder for Anthropic compatibility"""
        messages = state["messages"]

        # Remove all messages
        removal_operations = [RemoveMessage(id=m.id) for m in messages]

        # Add a minimal placeholder message
        placeholder = HumanMessage(content="Continue")

        return {"messages": removal_operations + [placeholder]}

    return delete_messages


        
