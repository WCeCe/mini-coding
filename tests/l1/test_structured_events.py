"""Phase 9: Structured Events Tests for L1 harness module."""
import json
import io
import pytest

from eval.harness.events import HarnessEvent, EventStage, EventAction
from eval.harness.parser import parse_events, smart_parse, ParseResult, parse_harness_steps_from_events
from eval.harness.fallback_parser import parse_fallback


class TestHarnessEvent:
    """Test HarnessEvent dataclass."""

    def test_create_gate_event(self):
        e = HarnessEvent(
            stage='gate',
            action='end',
            timestamp=1.0,
            data={'route': 'pipeline', 'intent_id': 'fix_bug'}
        )
        assert e.stage == 'gate'
        assert e.action == 'end'
        assert e.data['route'] == 'pipeline'

    def test_to_json(self):
        e = HarnessEvent(
            stage='gate',
            action='end',
            timestamp=1.0,
            data={'route': 'pipeline'}
        )
        json_str = e.to_json()
        parsed = json.loads(json_str)
        assert parsed['stage'] == 'gate'
        assert parsed['data']['route'] == 'pipeline'

    def test_from_json_valid(self):
        json_str = '{"stage": "gate", "action": "end", "timestamp": 1.0, "data": {"route": "pipeline"}}'
        e = HarnessEvent.from_json(json_str)
        assert e is not None
        assert e.stage == 'gate'
        assert e.data['route'] == 'pipeline'

    def test_from_json_invalid(self):
        e = HarnessEvent.from_json('not valid json')
        assert e is None

    def test_is_ok_true(self):
        e = HarnessEvent(stage='gate', action='end', timestamp=0, data={'status': 'ok'})
        assert e.is_ok is True

    def test_is_ok_false(self):
        e = HarnessEvent(stage='gate', action='end', timestamp=0, data={'status': 'fail'})
        assert e.is_ok is False

    def test_is_fail_true(self):
        e = HarnessEvent(stage='gate', action='end', timestamp=0, data={'status': 'fail'})
        assert e.is_fail is True

    def test_is_fail_false(self):
        e = HarnessEvent(stage='gate', action='end', timestamp=0, data={'status': 'ok'})
        assert e.is_fail is False


class TestParseResult:
    """Test ParseResult dataclass."""

    def test_gate_event_property(self):
        events = [
            HarnessEvent(stage='gate', action='end', timestamp=0, data={}),
            HarnessEvent(stage='locate', action='step', timestamp=0, data={}),
        ]
        result = ParseResult(events=events)
        assert result.gate_event is not None
        assert result.gate_event.stage == 'gate'

    def test_locate_events_property(self):
        events = [
            HarnessEvent(stage='gate', action='end', timestamp=0, data={}),
            HarnessEvent(stage='locate', action='step', timestamp=0, data={}),
            HarnessEvent(stage='locate', action='end', timestamp=0, data={}),
        ]
        result = ParseResult(events=events)
        assert len(result.locate_events) == 2

    def test_pipeline_ok_property(self):
        events = [
            HarnessEvent(stage='pipeline', action='end', timestamp=0, data={'status': 'ok'}),
        ]
        result = ParseResult(events=events)
        assert result.pipeline_ok is True

    def test_fallback_open_property(self):
        events = [
            HarnessEvent(stage='pipeline', action='fallback', timestamp=0, data={'reason': 'fallback_open'}),
        ]
        result = ParseResult(events=events)
        assert result.fallback_open is True


class TestParseEvents:
    """Test parse_events function."""

    def test_parse_single_event(self):
        json_str = '{"stage": "gate", "action": "end", "timestamp": 1.0, "data": {"route": "pipeline"}}'
        result = parse_events(json_str)
        assert len(result.events) == 1
        assert result.events[0].stage == 'gate'

    def test_parse_multiple_events(self):
        json_str = '\n'.join([
            '{"stage": "gate", "action": "end", "timestamp": 1.0, "data": {}}',
            '{"stage": "locate", "action": "step", "timestamp": 2.0, "data": {}}',
            '{"stage": "generate", "action": "start", "timestamp": 3.0, "data": {}}',
        ])
        result = parse_events(json_str)
        assert len(result.events) == 3

    def test_parse_with_errors(self):
        json_str = 'invalid json\n{"stage": "gate", "action": "end", "timestamp": 1.0, "data": {}}'
        result = parse_events(json_str)
        assert len(result.events) == 1
        assert len(result.errors) == 1


class TestParseHarnessSteps:
    """Test parse_harness_steps_from_events function."""

    def test_gate_step_format(self):
        events = [
            HarnessEvent(
                stage='gate',
                action='end',
                timestamp=0,
                data={'intent_id': 'fix_bug', 'confidence': 'high', 'route': 'pipeline'}
            ),
        ]
        steps = parse_harness_steps_from_events(events)
        assert len(steps) == 1
        assert steps[0]['step'] == 'gate'
        assert 'fix_bug' in steps[0]['detail']


class TestFallbackParser:
    """Test fallback regex parser."""

    def test_parse_legacy_gate_format(self):
        text = '[gate] intent_id=fix_bug confidence=high route=pipeline'
        result = parse_fallback(text)
        assert len(result.events) >= 1
        gate = result.gate_event
        assert gate is not None
        assert gate.data.get('intent_id') == 'fix_bug'

    def test_parse_legacy_step_format(self):
        text = '[harness] test 1/3 ok'
        result = parse_fallback(text)
        # Should parse the step event
        assert len(result.events) >= 1


class TestSmartParse:
    """Test smart_parse function."""

    def test_prefers_structured_events(self):
        # When structured events are present, use them
        json_str = '{"stage": "gate", "action": "end", "timestamp": 1.0, "data": {"route": "pipeline"}}'
        result = smart_parse(json_str)
        assert len(result.events) == 1

    def test_fallback_on_legacy(self):
        # When no structured events, fallback to regex
        text = '[gate] intent_id=fix_bug confidence=high route=pipeline'
        result = smart_parse(text)
        assert result.gate_event is not None
