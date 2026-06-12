use std::collections::{HashMap, VecDeque};

use pyo3::exceptions::{PyNotImplementedError, PyValueError};
use pyo3::prelude::*;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Side {
    Bid,
    Ask,
}

impl Side {
    fn as_str(self) -> &'static str {
        match self {
            Side::Bid => "bid",
            Side::Ask => "ask",
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Owner {
    Market,
    Us,
}

impl Owner {
    fn as_str(self) -> &'static str {
        match self {
            Owner::Market => "market",
            Owner::Us => "us",
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BookLevelEvent {
    pub side: Side,
    pub price: u64,
    pub qty: u64,
    pub delete: bool,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TradeEvent {
    pub ts_ns: u64,
    pub taker_side: Side,
    pub price: u64,
    pub qty: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct LimitOrderAction {
    pub order_id: u64,
    pub side: Side,
    pub price: u64,
    pub qty: u64,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct FillRecord {
    pub ts_ns: u64,
    pub order_id: u64,
    pub side: Side,
    pub price: u64,
    pub qty: u64,
    pub maker: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
struct QueueChunk {
    owner: Owner,
    qty: u64,
    order_id: Option<u64>,
}

impl QueueChunk {
    fn market(qty: u64) -> Self {
        Self {
            owner: Owner::Market,
            qty,
            order_id: None,
        }
    }

    fn us(qty: u64, order_id: u64) -> Self {
        Self {
            owner: Owner::Us,
            qty,
            order_id: Some(order_id),
        }
    }
}

#[derive(Clone, Debug)]
struct PriceLevelQueue {
    side: Side,
    price: u64,
    chunks: VecDeque<QueueChunk>,
    market_qty: u64,
    our_qty: u64,
}

impl PriceLevelQueue {
    fn new(side: Side, price: u64, market_qty: u64) -> Self {
        let mut chunks = VecDeque::new();
        if market_qty > 0 {
            chunks.push_back(QueueChunk::market(market_qty));
        }
        Self {
            side,
            price,
            chunks,
            market_qty,
            our_qty: 0,
        }
    }

    fn snapshot(&self) -> Vec<(String, u64, Option<u64>)> {
        self.chunks
            .iter()
            .map(|chunk| (chunk.owner.as_str().to_string(), chunk.qty, chunk.order_id))
            .collect()
    }

    fn append_market(&mut self, qty: u64) {
        if qty == 0 {
            return;
        }
        if self.our_qty == 0 && matches!(self.chunks.back(), Some(c) if c.owner == Owner::Market) {
            if let Some(chunk) = self.chunks.back_mut() {
                chunk.qty += qty;
            }
        } else {
            self.chunks.push_back(QueueChunk::market(qty));
        }
        self.market_qty += qty;
    }

    fn insert_our_order(&mut self, order_id: u64, qty: u64, ahead_fraction: f64) {
        let us_chunk = QueueChunk::us(qty, order_id);
        if self.our_qty > 0 {
            self.chunks.push_back(us_chunk);
            self.our_qty += qty;
            return;
        }

        let ahead_qty = (self.market_qty as f64 * ahead_fraction) as u64;
        self.insert_us_after_market_qty(us_chunk, ahead_qty);
        self.our_qty += qty;
    }

    fn insert_us_after_market_qty(&mut self, us_chunk: QueueChunk, ahead_qty: u64) {
        let mut remaining_ahead = ahead_qty;
        let mut inserted = false;
        let mut rebuilt = VecDeque::new();

        while let Some(chunk) = self.chunks.pop_front() {
            if inserted || chunk.owner == Owner::Us {
                rebuilt.push_back(chunk);
                continue;
            }

            if remaining_ahead >= chunk.qty {
                remaining_ahead -= chunk.qty;
                rebuilt.push_back(chunk);
                continue;
            }

            if remaining_ahead > 0 {
                rebuilt.push_back(QueueChunk::market(remaining_ahead));
            }
            rebuilt.push_back(us_chunk.clone());
            inserted = true;
            let tail_qty = chunk.qty - remaining_ahead;
            if tail_qty > 0 {
                rebuilt.push_back(QueueChunk::market(tail_qty));
            }
            remaining_ahead = 0;
        }

        if !inserted {
            rebuilt.push_back(us_chunk);
        }
        self.chunks = rebuilt;
    }

    fn reduce_market(&mut self, qty: u64, optimistic_cancel_probability: f64) -> u64 {
        if qty == 0 {
            return 0;
        }
        let front_qty = (qty as f64 * optimistic_cancel_probability) as u64;
        let back_qty = qty - front_qty;
        let unfilled_front = self.remove_market(front_qty, true);
        let unfilled_back = self.remove_market(back_qty, false);
        let remaining = unfilled_front + unfilled_back;
        if remaining > 0 {
            self.remove_market(remaining, true)
        } else {
            0
        }
    }

    fn remove_market(&mut self, qty: u64, from_front: bool) -> u64 {
        let mut remaining = qty;
        while remaining > 0 && self.market_qty > 0 {
            let Some(index) = self.find_market_index(from_front) else {
                break;
            };
            let chunk = self.chunks.get_mut(index).expect("market index must exist");
            let take = chunk.qty.min(remaining);
            chunk.qty -= take;
            self.market_qty -= take;
            remaining -= take;
            if chunk.qty == 0 {
                self.chunks.remove(index);
            }
        }
        remaining
    }

    fn find_market_index(&self, from_front: bool) -> Option<usize> {
        if self.chunks.is_empty() {
            return None;
        }
        if from_front {
            if self.chunks.front().is_some_and(|c| c.owner == Owner::Market) {
                return Some(0);
            }
            return self
                .chunks
                .iter()
                .position(|chunk| chunk.owner == Owner::Market);
        }
        if self.chunks.back().is_some_and(|c| c.owner == Owner::Market) {
            return Some(self.chunks.len() - 1);
        }
        self.chunks
            .iter()
            .rposition(|chunk| chunk.owner == Owner::Market)
    }

    fn consume_trade(&mut self, qty: u64, ts_ns: u64) -> Vec<FillRecord> {
        let mut fills = Vec::new();
        let mut remaining = qty;
        while remaining > 0 {
            let Some(chunk) = self.chunks.front_mut() else {
                break;
            };
            let take = chunk.qty.min(remaining);
            if chunk.owner == Owner::Us {
                fills.push(FillRecord {
                    ts_ns,
                    order_id: chunk.order_id.expect("us chunk must have order id"),
                    side: self.side,
                    price: self.price,
                    qty: take,
                    maker: true,
                });
                self.our_qty -= take;
            } else {
                self.market_qty -= take;
            }
            chunk.qty -= take;
            remaining -= take;
            if chunk.qty == 0 {
                self.chunks.pop_front();
            }
        }
        fills
    }
}

#[derive(Clone, Debug)]
struct BookLevelState {
    side: Side,
    price: u64,
    market_qty: u64,
    queue: Option<PriceLevelQueue>,
}

impl BookLevelState {
    fn new(side: Side, price: u64, market_qty: u64) -> Self {
        Self {
            side,
            price,
            market_qty,
            queue: None,
        }
    }

    fn total_qty(&self) -> u64 {
        if let Some(queue) = &self.queue {
            queue.market_qty + queue.our_qty
        } else {
            self.market_qty
        }
    }

    fn snapshot(&self) -> Vec<(String, u64, Option<u64>)> {
        if let Some(queue) = &self.queue {
            return queue.snapshot();
        }
        if self.market_qty == 0 {
            Vec::new()
        } else {
            vec![("market".to_string(), self.market_qty, None)]
        }
    }

    fn promote(&mut self) -> &mut PriceLevelQueue {
        if self.queue.is_none() {
            self.queue = Some(PriceLevelQueue::new(self.side, self.price, self.market_qty));
            self.market_qty = 0;
        }
        self.queue.as_mut().expect("queue must exist after promotion")
    }
}

pub struct QueueConfig {
    placement_ahead_fraction: f64,
    optimistic_cancel_probability: f64,
}

impl Default for QueueConfig {
    fn default() -> Self {
        Self {
            placement_ahead_fraction: 1.0,
            optimistic_cancel_probability: 0.0,
        }
    }
}

#[derive(Default)]
pub struct CompiledReplayCore {
    config: QueueConfig,
    bids: HashMap<u64, BookLevelState>,
    asks: HashMap<u64, BookLevelState>,
}

impl CompiledReplayCore {
    pub fn new(config: QueueConfig) -> Self {
        Self {
            config,
            bids: HashMap::new(),
            asks: HashMap::new(),
        }
    }

    pub fn apply_book_event(&mut self, event: BookLevelEvent) {
        let optimistic_cancel_probability = self.config.optimistic_cancel_probability;
        let levels = self.levels_mut(event.side);
        if event.delete {
            levels.remove(&event.price);
            return;
        }

        let Some(state) = levels.get_mut(&event.price) else {
            if event.qty > 0 {
                levels.insert(
                    event.price,
                    BookLevelState::new(event.side, event.price, event.qty),
                );
            }
            return;
        };

        let Some(queue) = state.queue.as_mut() else {
            if event.qty > 0 {
                state.market_qty = event.qty;
            } else {
                levels.remove(&event.price);
            }
            return;
        };

        let current = queue.market_qty;
        if event.qty > current {
            queue.append_market(event.qty - current);
        } else if event.qty < current {
            queue.reduce_market(current - event.qty, optimistic_cancel_probability);
        }
        if state.total_qty() == 0 {
            levels.remove(&event.price);
        }
    }

    pub fn apply_trade_event(&mut self, event: TradeEvent) -> Vec<FillRecord> {
        let resting_side = match event.taker_side {
            Side::Bid => Side::Ask,
            Side::Ask => Side::Bid,
        };
        let levels = self.levels_mut(resting_side);
        let Some(state) = levels.get_mut(&event.price) else {
            return Vec::new();
        };
        let Some(queue) = state.queue.as_mut() else {
            state.market_qty = state.market_qty.saturating_sub(event.qty);
            if state.market_qty == 0 {
                levels.remove(&event.price);
            }
            return Vec::new();
        };
        let fills = queue.consume_trade(event.qty, event.ts_ns);
        if state.total_qty() == 0 {
            levels.remove(&event.price);
        }
        fills
    }

    pub fn apply_limit_order(&mut self, action: LimitOrderAction) {
        let placement_ahead_fraction = self.config.placement_ahead_fraction;
        let levels = self.levels_mut(action.side);
        let state = levels
            .entry(action.price)
            .or_insert_with(|| BookLevelState::new(action.side, action.price, 0));
        let queue = state.promote();
        queue.insert_our_order(action.order_id, action.qty, placement_ahead_fraction);
    }

    pub fn snapshot(&self, side: Side, price: u64) -> Vec<(String, u64, Option<u64>)> {
        self.levels(side)
            .get(&price)
            .map(BookLevelState::snapshot)
            .unwrap_or_default()
    }

    fn levels(&self, side: Side) -> &HashMap<u64, BookLevelState> {
        match side {
            Side::Bid => &self.bids,
            Side::Ask => &self.asks,
        }
    }

    fn levels_mut(&mut self, side: Side) -> &mut HashMap<u64, BookLevelState> {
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
    fn new(config: Option<&Bound<'_, PyAny>>) -> PyResult<Self> {
        Ok(Self {
            core: CompiledReplayCore::new(extract_config(config)?),
        })
    }

    #[staticmethod]
    fn supported_fixture_names() -> Vec<&'static str> {
        vec![
            "pure_market_trade",
            "promotion_maker_fill",
            "reduction_then_fill",
        ]
    }

    fn apply_market_event(&mut self, event: &Bound<'_, PyAny>) -> PyResult<Vec<Py<PyAny>>> {
        if event.hasattr("taker_side")? {
            let fills = self.core.apply_trade_event(TradeEvent {
                ts_ns: event.getattr("ts_ns")?.extract::<u64>()?,
                taker_side: extract_side(event.getattr("taker_side")?)?,
                price: event.getattr("price")?.extract()?,
                qty: event.getattr("qty")?.extract()?,
            });
            return fills_to_python(event.py(), fills);
        }

        self.core.apply_book_event(BookLevelEvent {
            side: extract_side(event.getattr("side")?)?,
            price: event.getattr("price")?.extract()?,
            qty: event.getattr("qty")?.extract()?,
            delete: extract_book_action_is_delete(event.getattr("action")?)?,
        });
        Ok(Vec::new())
    }

    fn apply_order_action(&mut self, action: &Bound<'_, PyAny>) -> PyResult<Vec<Py<PyAny>>> {
        if !action.hasattr("price")? {
            return Err(PyNotImplementedError::new_err(
                "compiled backend only supports limit order actions",
            ));
        }
        self.core.apply_limit_order(LimitOrderAction {
            order_id: action.getattr("order_id")?.extract::<u64>()?,
            side: extract_side(action.getattr("side")?)?,
            price: action.getattr("price")?.extract::<u64>()?,
            qty: action.getattr("qty")?.extract::<u64>()?,
        });
        Ok(Vec::new())
    }

    fn snapshot(&self, side: &Bound<'_, PyAny>, price: u64) -> PyResult<Vec<(String, u64, Option<u64>)>> {
        Ok(self.core.snapshot(extract_side(side.clone())?, price))
    }
}

fn extract_config(config: Option<&Bound<'_, PyAny>>) -> PyResult<QueueConfig> {
    let Some(config) = config else {
        return Ok(QueueConfig::default());
    };
    Ok(QueueConfig {
        placement_ahead_fraction: config
            .getattr("placement_ahead_fraction")?
            .extract::<f64>()?,
        optimistic_cancel_probability: config
            .getattr("optimistic_cancel_probability")?
            .extract::<f64>()?,
    })
}

fn parse_side(value: &str) -> PyResult<Side> {
    match value {
        "bid" => Ok(Side::Bid),
        "ask" => Ok(Side::Ask),
        _ => Err(PyValueError::new_err(format!("unsupported side: {value}"))),
    }
}

fn extract_side(value: Bound<'_, PyAny>) -> PyResult<Side> {
    if let Ok(raw) = value.extract::<String>() {
        return parse_side(&raw);
    }
    let raw = value.getattr("value")?.extract::<String>()?;
    parse_side(&raw)
}

fn extract_book_action_is_delete(value: Bound<'_, PyAny>) -> PyResult<bool> {
    if let Ok(raw) = value.extract::<String>() {
        return Ok(raw == "delete");
    }
    let raw = value.getattr("value")?.extract::<String>()?;
    Ok(raw == "delete")
}

fn fills_to_python(py: Python<'_>, fills: Vec<FillRecord>) -> PyResult<Vec<Py<PyAny>>> {
    let types = py.import("types")?;
    let simple_namespace = types.getattr("SimpleNamespace")?;
    let mut out = Vec::with_capacity(fills.len());
    for fill in fills {
        let side = simple_namespace.call0()?;
        side.setattr("value", fill.side.as_str())?;
        let obj = simple_namespace.call0()?;
        obj.setattr("ts_ns", fill.ts_ns)?;
        obj.setattr("order_id", fill.order_id)?;
        obj.setattr("side", side)?;
        obj.setattr("price", fill.price)?;
        obj.setattr("qty", fill.qty)?;
        obj.setattr("maker", fill.maker)?;
        out.push(obj.unbind());
    }
    Ok(out)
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
        let mut engine = CompiledReplayCore::new(QueueConfig::default());
        engine.apply_book_event(BookLevelEvent {
            side: Side::Bid,
            price: 100,
            qty: 10,
            delete: false,
        });
        engine.apply_trade_event(TradeEvent {
            ts_ns: 2,
            taker_side: Side::Ask,
            price: 100,
            qty: 4,
        });

        assert_eq!(engine.snapshot(Side::Bid, 100), vec![("market".to_string(), 6, None)]);
    }

    #[test]
    fn promotion_maker_fill_matches_golden_scenario() {
        let mut engine = CompiledReplayCore::new(QueueConfig {
            placement_ahead_fraction: 0.5,
            optimistic_cancel_probability: 0.0,
        });
        engine.apply_book_event(BookLevelEvent {
            side: Side::Bid,
            price: 100,
            qty: 10,
            delete: false,
        });
        engine.apply_limit_order(LimitOrderAction {
            order_id: 1,
            side: Side::Bid,
            price: 100,
            qty: 3,
        });
        let fills = engine.apply_trade_event(TradeEvent {
            ts_ns: 3,
            taker_side: Side::Ask,
            price: 100,
            qty: 7,
        });

        assert_eq!(
            fills,
            vec![FillRecord {
                ts_ns: 3,
                order_id: 1,
                side: Side::Bid,
                price: 100,
                qty: 2,
                maker: true,
            }]
        );
        assert_eq!(
            engine.snapshot(Side::Bid, 100),
            vec![("us".to_string(), 1, Some(1)), ("market".to_string(), 5, None)]
        );
    }

    #[test]
    fn reduction_then_fill_matches_golden_scenario() {
        let mut engine = CompiledReplayCore::new(QueueConfig {
            placement_ahead_fraction: 0.75,
            optimistic_cancel_probability: 1.0,
        });
        engine.apply_book_event(BookLevelEvent {
            side: Side::Bid,
            price: 100,
            qty: 100,
            delete: false,
        });
        engine.apply_limit_order(LimitOrderAction {
            order_id: 7,
            side: Side::Bid,
            price: 100,
            qty: 5,
        });
        engine.apply_book_event(BookLevelEvent {
            side: Side::Bid,
            price: 100,
            qty: 70,
            delete: false,
        });
        let fills = engine.apply_trade_event(TradeEvent {
            ts_ns: 4,
            taker_side: Side::Ask,
            price: 100,
            qty: 47,
        });

        assert_eq!(
            fills,
            vec![FillRecord {
                ts_ns: 4,
                order_id: 7,
                side: Side::Bid,
                price: 100,
                qty: 2,
                maker: true,
            }]
        );
        assert_eq!(
            engine.snapshot(Side::Bid, 100),
            vec![("us".to_string(), 3, Some(7)), ("market".to_string(), 25, None)]
        );
    }
}
