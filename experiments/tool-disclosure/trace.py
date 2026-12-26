"""Inspect public synthetic calls and metering without a model, account or network."""
import argparse
import runpy
from pathlib import Path


def show(row, protocol, show_input):
    task = protocol["P"]["tasks"][row["task"] - 1]
    arm = row["arm"]
    print(f"Run {row['n']:02d} | round {row['round']} | task {task['id']} | {arm}")
    print("  Task:", task["prompt"])
    if show_input:
        print("  Base:", protocol["BASE"])
        print("  Developer:", protocol["instruction"](arm))
        print("  Fixed tools:", protocol["j"](protocol["tools"]))
    print(f"  Initially visible definitions: {row['initial']}/24")
    judge = protocol["Judge"](task, arm)
    for i, event in enumerate(row["events"], 1):
        if event["kind"] == "discover":
            name, args = "list_group", {"group": event["group"]}
        elif event["kind"] == "read":
            name = "read_record"
            args = {"function_name": event["fn"], "key": event["key"]}
        else:
            raise ValueError("Unknown event type")
        entry, response = judge.handle(name, args)
        if not event["ack"]:
            raise ValueError("No recorded acknowledgement")
        judge.ack(entry)
        if entry != event:
            raise ValueError("Reconstructed call differs from observation")
        if name == "list_group" and not show_input:
            result = ", ".join(f["name"] for f in response["functions"])
        else:
            result = protocol["j"](response)
        print(f"  {i}. {name} {protocol['j'](args)} -> {result}")
    if not row["events"]:
        print("  No tool calls")
    print("  Expected (fixture):", task["expected"])
    print("  Recorded exact match:", row["exact"], "| passed:", row["passed"])
    increments = [s["lastTotal"] for s in row["usage"]]
    final = row["usage"][-1]["cum"]["totalTokens"]
    print("  Tokens:", " + ".join(map(str, increments)), "=", final)
    print(f"  Turn: {row['elapsed']:.3f} s | session: {row['duration']:.3f} s\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--run", type=int, choices=range(1, 21), default=1)
    group.add_argument("--all", action="store_true", help="Print all 20 runs in order")
    cli.add_argument("--show-input", action="store_true",
                     help="Include reconstructed instructions, tools and full synthetic responses")
    args = cli.parse_args()
    verifier = runpy.run_path(str(Path(__file__).with_name("verify.py")))
    rows = verifier["verify"]()
    print("Offline replay. Returns are rebuilt from fixtures. Original replies are not stored.\n")
    for row in rows:
        if args.all or row["n"] == args.run:
            show(row, verifier["ns"], args.show_input)


if __name__ == "__main__":
    main()
