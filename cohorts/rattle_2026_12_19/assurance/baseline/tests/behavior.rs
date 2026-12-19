mod policy;
use policy::{decide, reserve};

fn evaluate(tool: u8, scoped: bool, rd: bool, snd: bool, pay: bool, approved: bool, balance: u64, cost: u64) -> (u8, u64) {
    (decide(tool, scoped, rd, snd, pay, approved, balance, cost),
     reserve(tool, scoped, rd, snd, pay, approved, balance, cost))
}

#[test]
fn checks_all_tool_ids_and_flag_combinations_at_budget_boundaries() {
    let amounts = [0, 1, 10, 11, u64::MAX - 1, u64::MAX];
    for tool in 0..=u8::MAX {
        for flags in 0u8..32 {
            let scoped = flags & 1 != 0;
            let rd = flags & 2 != 0;
            let snd = flags & 4 != 0;
            let pay = flags & 8 != 0;
            let approved = flags & 16 != 0;
            for balance in amounts {
                for cost in amounts {
                    let actual = evaluate(tool, scoped, rd, snd, pay, approved, balance, cost);
                    let grant = [rd, snd, pay].get(tool as usize).copied().unwrap_or(false);
                    let expected = match (scoped && grant, balance.checked_sub(cost), tool == 0 || approved) {
                        (false, _, _) => (0, balance),
                        (true, None, _) => (1, balance),
                        (true, Some(_), false) => (2, balance),
                        (true, Some(rest), true) => (3, rest),
                    };
                    assert_eq!(actual, expected, "tool={tool} flags={flags} balance={balance} cost={cost}");
                }
            }
        }
    }
}

#[test]
fn reservations_are_sequential_and_cannot_exceed_the_budget() {
    let first = evaluate(2, true, false, false, true, true, 100, 70);
    let second = evaluate(2, true, false, false, true, true, first.1, 31);
    let third = evaluate(2, true, false, false, true, true, second.1, 30);
    assert_eq!(first, (3, 30));
    assert_eq!(second, (1, 30));
    assert_eq!(third, (3, 0));
}
