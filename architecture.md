# Cloud Cost Reviewer -- Architecture

## How It Works

```
User describes cloud setup and monthly bill
        |
        +---> [review_compute_costs]                 \
        |       servers, containers, idle resources   |
        |                                              |
        +---> [review_storage_costs]                  +--> run in PARALLEL
        |       volumes, backups, storage tiers        |
        |                                              |
        +---> [review_network_and_data_transfer]      /
                egress, load balancers, regions
                          |
                          v
               [decide_optimization_scope]
                  reads all 3 reviews
                    /             \
       focused tuning               major changes
             |                            |
             v                            v
 [quick_savings_checklist]   [cost_optimization_roadmap]
             \                            /
              \                          /
                  Final output printed
```

The graph offers recommendations based on the description the user provides. It
does not connect to a cloud account, inspect live resources, or apply changes.
Savings and resource details should be verified against provider billing and
monitoring data before acting.

## Interactive Mode

```
$ python cloud_cost_reviewer_graph.py

  ============================================================
    CLOUD COST REVIEWER
  ============================================================

    Describe your cloud setup and monthly bill.
    Include providers, services, regions, usage, and costs if known.
    Type 'quit' to exit.

  Cloud setup > Two regions, 4 VMs, object storage, and about $900/month...
  ...graph runs...
    RECOMMENDATION
    QUICK SAVINGS CHECKLIST
    ...

  Cloud setup > quit
  Goodbye!
```

## Graph Structure (Detailed)

```
                            +-------+
                            | START |
                            +---+---+
                                |
                    PARALLEL FAN-OUT (3 edges)
                 /              |               \
                v               v                v
     +----------+-----+ +--------+-------+ +------+-------------------+
     | review_compute | | review_storage | | review_network_and_      |
     | _costs         | | _costs         | | data_transfer            |
     |                | |                | |                          |
     | VM/container   | | Volumes, old   | | Egress, load balancers,  |
     | sizing, idle   | | backups, tiers | | cross-region traffic     |
     +----------+-----+ +--------+-------+ +------+-------------------+
                 \              |               /
                  FAN-IN (all specialist reviews finish)
                                |
                                v
                  +-------------+--------------+
                  | decide_optimization_scope  |
                  |                            |
                  | Reads setup and all 3      |
                  | specialist reviews        |
                  | Returns structured result:|
                  | {needs_major_optimization, |
                  |  reason}                   |
                  +-------------+--------------+
                                |
                       CONDITIONAL EDGE
                    route_after_decision()
                         /           \
        false (focused tuning)        true (phased effort)
                     v                      v
        +------------+----------+  +--------+-------------------+
        | quick_savings_        |  | cost_optimization_        |
        | checklist             |  | roadmap                   |
        |                       |  |                           |
        | Prioritized, lower-   |  | Phased plan with baseline,|
        | risk checks/actions   |  | priorities, validation,   |
        | and health validation |  | dependencies, and metrics|
        +------------+----------+  +--------+-------------------+
                     \                      /
                      \                    /
                         +---+----+
                         |  END   |
                         +--------+
```

## State Fields

```
CloudCostState
|
|-- cloud_setup                 <-- set by user input
|-- compute_review              <-- written by review_compute_costs
|-- storage_review              <-- written by review_storage_costs
|-- network_review              <-- written by review_network_and_data_transfer
|-- needs_major_optimization    <-- written by decide_optimization_scope
|-- decision_reason             <-- written by decide_optimization_scope
|-- final_recommendation        <-- written by one final node
|-- messages                    <-- appended by all nodes (operator.add)
```

## LangGraph Concepts Used

| Concept | Where in Code | What It Does |
|---------|--------------|--------------|
| State (Pydantic) | `CloudCostState` | Typed data shared between graph nodes |
| Structured Output | `OptimizationDecision` | Validates the decision and its explanation |
| Nodes | `review_*`, `decide_optimization_scope`, final nodes | Each function performs one review or recommendation task |
| Parallel Execution | Three edges from `START` | Runs the compute, storage, and network reviews concurrently |
| Fan-In | Three edges into `decide_optimization_scope` | Waits for every specialist review before deciding |
| Conditional Edge | `route_after_decision()` | Routes to quick tuning or a major roadmap |
| Graph Compilation | `graph.compile()` | Turns the graph definition into runnable `app` |
| Invocation | `app.invoke({...})` | Runs the graph with the user's cloud setup |
| Message Accumulation | `Annotated[list[str], operator.add]` | Appends log entries from parallel nodes without overwriting |

## Tech Stack

| Component | Purpose |
|-----------|---------|
| LangGraph | Graph orchestration -- state, nodes, parallel edges, and routing |
| LangChain OpenAI | `ChatOpenAI` model integration |
| OpenAI | `gpt-4.1-mini` for cost reviews and recommendations |
| Pydantic | State validation and structured decision output |
| python-dotenv | Loads `OPENAI_API_KEY` from `.env` |

## File Structure

```
Cloud_Cost_Reviewer/
|-- cloud_cost_reviewer_graph.py  Main code (graph + interactive loop)
|-- architecture.md              This file
|-- requirements.txt             Runtime dependencies
|-- .env                         OPENAI_API_KEY (local only; do not commit)
```
