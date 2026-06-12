use std::collections::HashMap;

use pyo3::prelude::*;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Side {
    Bid,
    Ask,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BookLevelEvent {
    pub side: Side,
    pub price: u64,
    pub qty: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TradeEvent {
    pub taker_side: Side,
    pub price: u64,
    pub qty: u64,
}

#[derive(Default)]
pub struct CompiledReplayCore {
    bids: HashMap<u64, u64>,
    asks: HashMap<u64, u64>,
}

impl CompiledReplayCore {
    pub fn apply_book_event(&mut self, event: BookLevelEvent) {
        let levels = self.levels_mut(event.side);
        if event.qty == 0 {
            levels.remove(&event.price);
        } else {
            levels.insert(event.price, event.qty);
        }
    }

    pub fn apply_trade_event(&mut self, event: TradeEvent) {
        let resting_side = match event.taker_side {
            Side::Bid => Side::Ask,
            Side::Ask => Side::Bid,
        };
        let levels = self.levels_mut(resting_side);
        let Some(level_qty) = levels.get_mut(&event.price) else {
            return;
        };
        *level_qty = level_qty.saturating_sub(event.qty);
        if *level_qty == 0 {
            levels.remove(&event.price);
        }
    }

    pub fn snapshot(&self, side: Side, price: u64) -> Vec<(&'static str, u64, Option<u64>)> {
        let Some(qty) = self.levels(side).get(&price) else {
            return Vec::new();
        };
        vec![("market", *qty, None)]
    }

    fn levels(&self, side: Side) -> &HashMap<u64, u64> {
        match side {
            Side::Bid => &self.bids,
            Side::Ask => &self.asks,
        }
    }

    fn levels_mut(&mut self, side: Side) -> &mut HashMap<u64, u64> {
        match side {
            Side::Bid => &mut self.bids,
            Side::Ask => &mut self.asks,
        }
    }
}

#[pyclass]
#[derive(Default)]
struct CompiledReplayEngine {
    core: CompiledReplayCore,
}

#[pymethods]
impl CompiledReplayEngine {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    fn snapshot(&self, side: &str, price: u64) -> Vec<(String, u64, Option<u64>)> {
        self.core
            .snapshot(parse_side(side), price)
            .into_iter()
            .map(|(owner, qty, order_id)| (owner.to_string(), qty, order_id))
            .collect()
    }
}

fn parse_side(value: &str) -> Side {
    match value {
        "bid" => Side::Bid,
        "ask" => Side::Ask,
        _ => panic!("unsupported side: {value}"),
    }
}

#[pymodule]
fn trilobite_sim_compiled(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<CompiledReplayEngine>()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pure_market_trade_matches_golden_scenario() {
        let mut engine = CompiledReplayCore::default();
        engine.apply_book_event(BookLevelEvent {
            side: Side::Bid,
            price: 100,
            qty: 10,
        });
        engine.apply_trade_event(TradeEvent {
            taker_side: Side::Ask,
            price: 100,
            qty: 4,
        });

        assert_eq!(engine.snapshot(Side::Bid, 100), vec![("market", 6, None)]);
    }
}
