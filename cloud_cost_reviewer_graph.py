# =============================================================================
# Cloud Cost Reviewer -- A LangGraph Learning Project
# =============================================================================
#
# A user describes their cloud setup and monthly bill. Three specialists review
# compute, storage, and network costs in parallel. A decision node then routes
# the request to quick savings suggestions or a broader optimization roadmap.
#
# LANGGRAPH CONCEPTS COVERED:
# 1. State Management (Pydantic) -- cloud setup and review results flow through
#    the graph
# 2. Parallel Execution -- three cost specialists review the setup concurrently
# 3. Fan-in -- all specialist reviews are collected before the decision
# 4. Conditional Edges -- route to quick tuning or a major optimization roadmap
# 5. Graph Compilation -- compile and invoke the graph as an application
#
# HOW TO RUN:
#   pip install -r requirements.txt
#   Add OPENAI_API_KEY to .env
#   python cloud_cost_reviewer_graph.py
#
# =============================================================================

import operator
from typing import Annotated

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

load_dotenv()


class CloudCostState(BaseModel):
    cloud_setup: str = ""
    compute_review: str = ""
    storage_review: str = ""
    network_review: str = ""
    needs_major_optimization: bool = False
    decision_reason: str = ""
    final_recommendation: str = ""
    messages: Annotated[list[str], operator.add] = Field(default_factory=list)


class OptimizationDecision(BaseModel):
    needs_major_optimization: bool = Field(
        description=(
            "True when the setup needs structural, cross-service, or phased changes; "
            "otherwise false for focused tuning"
        )
    )
    reason: str = Field(description="Brief explanation for the chosen optimization scope")


llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0.3)
decision_llm = llm.with_structured_output(OptimizationDecision)


def review_compute_costs(state: CloudCostState) -> dict:
    response = llm.invoke(
        "You are a cloud compute cost specialist. Review the user's description "
        "for oversized or underutilized virtual machines, idle resources, "
        "unnecessary always-on servers, and container sizing or scaling issues. "
        "Only make claims supported by the provided details. Suggest practical "
        "checks and possible actions, note missing data, and flag changes that "
        "need performance or availability validation. Do not promise exact "
        "savings unless the user supplied enough data to calculate them.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}"
    )
    return {
        "compute_review": response.content,
        "messages": ["[review_compute_costs] Compute review complete"],
    }


def review_storage_costs(state: CloudCostState) -> dict:
    response = llm.invoke(
        "You are a cloud storage cost specialist. Review the user's description "
        "for unused volumes, old or redundant backups and snapshots, oversized "
        "storage, and storage tiers that may not match access needs. Only make "
        "claims supported by the provided details. Suggest practical checks and "
        "possible actions, note missing data, and call out retention, recovery, "
        "and performance risks before recommending deletion or tier changes. "
        "Do not promise exact savings unless the user supplied enough data to "
        "calculate them.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}"
    )
    return {
        "storage_review": response.content,
        "messages": ["[review_storage_costs] Storage review complete"],
    }


def review_network_and_data_transfer(state: CloudCostState) -> dict:
    response = llm.invoke(
        "You are a cloud networking cost specialist. Review the user's "
        "description for expensive data transfer, cross-region traffic, "
        "unnecessary load balancers, and avoidable egress or inter-service "
        "traffic. Only make claims supported by the provided details. Suggest "
        "practical measurements and possible actions, note missing data, and "
        "flag latency, availability, and architecture tradeoffs. Do not promise "
        "exact savings unless the user supplied enough data to calculate them.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}"
    )
    return {
        "network_review": response.content,
        "messages": [
            "[review_network_and_data_transfer] Network and transfer review complete"
        ],
    }


def decide_optimization_scope(state: CloudCostState) -> dict:
    decision = decision_llm.invoke(
        "Decide whether this cloud setup primarily needs quick tuning or a major "
        "optimization effort. Recommend major optimization when the reviews "
        "indicate structural or cross-service changes, multiple significant "
        "unknowns requiring investigation, or coordinated phased work. Otherwise "
        "choose focused quick tuning. Base the decision on the user description "
        "and all three specialist reviews; do not infer costs or savings that "
        "were not provided.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}\n\n"
        f"COMPUTE REVIEW:\n{state.compute_review}\n\n"
        f"STORAGE REVIEW:\n{state.storage_review}\n\n"
        f"NETWORK AND DATA TRANSFER REVIEW:\n{state.network_review}"
    )
    return {
        "needs_major_optimization": decision.needs_major_optimization,
        "decision_reason": decision.reason,
        "messages": [
            "[decide_optimization_scope] "
            f"major_optimization={decision.needs_major_optimization}"
        ],
    }


def quick_savings_checklist(state: CloudCostState) -> dict:
    response = llm.invoke(
        "You are a pragmatic cloud cost advisor. Create a prioritized quick "
        "savings checklist based on the setup and specialist reviews below. "
        "Focus on low-risk checks and reversible tuning. For each item, state "
        "what to inspect, a safe next action, and how to verify cost and service "
        "health afterward. Identify any action that requires approval or a "
        "backup first. Do not claim guaranteed savings; distinguish confirmed "
        "opportunities from items that need measurement.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}\n\n"
        f"COMPUTE REVIEW:\n{state.compute_review}\n\n"
        f"STORAGE REVIEW:\n{state.storage_review}\n\n"
        f"NETWORK AND DATA TRANSFER REVIEW:\n{state.network_review}\n\n"
        f"Decision: {state.decision_reason}"
    )
    return {
        "final_recommendation": (
            f"QUICK SAVINGS CHECKLIST\n{'=' * 35}\n{response.content}"
        ),
        "messages": ["[quick_savings_checklist] Quick checklist generated"],
    }


def cost_optimization_roadmap(state: CloudCostState) -> dict:
    response = llm.invoke(
        "You are a cloud cost optimization architect. Build a phased roadmap "
        "based on the setup and specialist reviews below. Include: (1) establish "
        "a cost and performance baseline and gather missing data, (2) prioritize "
        "compute, storage, and network work by impact, effort, and risk, and "
        "(3) validate, roll out safely, and monitor results. For each phase, "
        "include concrete actions, dependencies or approvals, and success "
        "measures. Preserve reliability, security, backups, and recovery "
        "requirements. Do not invent dollar savings or promise outcomes; call "
        "out where measurement is needed.\n\n"
        f"Cloud setup and bill:\n{state.cloud_setup}\n\n"
        f"COMPUTE REVIEW:\n{state.compute_review}\n\n"
        f"STORAGE REVIEW:\n{state.storage_review}\n\n"
        f"NETWORK AND DATA TRANSFER REVIEW:\n{state.network_review}\n\n"
        f"Decision: {state.decision_reason}"
    )
    return {
        "final_recommendation": (
            f"CLOUD COST OPTIMIZATION ROADMAP\n{'=' * 40}\n{response.content}"
        ),
        "messages": ["[cost_optimization_roadmap] Optimization roadmap generated"],
    }


def route_after_decision(state: CloudCostState) -> str:
    if state.needs_major_optimization:
        return "major"
    return "quick"


graph = StateGraph(CloudCostState)

graph.add_node("review_compute_costs", review_compute_costs)
graph.add_node("review_storage_costs", review_storage_costs)
graph.add_node(
    "review_network_and_data_transfer", review_network_and_data_transfer
)
graph.add_node("decide_optimization_scope", decide_optimization_scope)
graph.add_node("quick_savings_checklist", quick_savings_checklist)
graph.add_node("cost_optimization_roadmap", cost_optimization_roadmap)

graph.add_edge(START, "review_compute_costs")
graph.add_edge(START, "review_storage_costs")
graph.add_edge(START, "review_network_and_data_transfer")

graph.add_edge("review_compute_costs", "decide_optimization_scope")
graph.add_edge("review_storage_costs", "decide_optimization_scope")
graph.add_edge("review_network_and_data_transfer", "decide_optimization_scope")

graph.add_conditional_edges(
    "decide_optimization_scope",
    route_after_decision,
    {
        "quick": "quick_savings_checklist",
        "major": "cost_optimization_roadmap",
    },
)

graph.add_edge("quick_savings_checklist", END)
graph.add_edge("cost_optimization_roadmap", END)

app = graph.compile()


def run_cost_review(cloud_setup: str) -> dict:
    print("=" * 60)
    print("  CLOUD COST REVIEWER")
    print(f"  Setup: {cloud_setup}")
    print("=" * 60)

    result = app.invoke(
        {
            "cloud_setup": cloud_setup,
            "messages": [],
        }
    )

    print("\n" + "=" * 60)
    print("  RECOMMENDATION")
    print("=" * 60)
    print(f"\n{result['final_recommendation']}")

    print("\n" + "-" * 60)
    print("  MESSAGE LOG")
    print("-" * 60)
    for message in result["messages"]:
        print(f"  {message}")

    return result


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  CLOUD COST REVIEWER")
    print("=" * 60)
    print("\n  Describe your cloud setup and monthly bill.")
    print("  Include providers, services, regions, usage, and costs if known.")
    print("  Type 'quit' to exit.\n")

    while True:
        cloud_setup = input("  Cloud setup > ").strip()

        if cloud_setup.lower() in ("quit", "exit", "q"):
            print("\n  Goodbye!\n")
            break

        if not cloud_setup:
            continue

        run_cost_review(cloud_setup)
        print("\n")
