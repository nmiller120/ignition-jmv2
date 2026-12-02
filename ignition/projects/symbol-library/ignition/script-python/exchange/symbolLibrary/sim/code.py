"""exchange.symbolLibrary.sim -- Symbol Library simulator.

ensure_tags() creates [default]Exchange/SymbolLibrary/Sim/* if missing. Every
driven tag is an EXPRESSION tag, so the simulation runs on the gateway
unattended and survives restarts -- no background loop, no open session
required.
"""
import system

PROV = "[default]"
BASE = "Sim"
ROOT = "[default]Exchange/SymbolLibrary/Sim/"

# millisecond-of-hour counters. PRIMARY is smooth (500 ms); FALLBACK steps
# once per second and is used only if toMillis() is not available.
MS_PRIMARY  = "(toMillis(now(500)) % 3600000)"
MS_FALLBACK = "((getMinute(now(500)) * 60 + getSecond(now(500))) * 1000)"


def _expr(name, dtype, expression, rate):
	"""Build an expression-driven AtomicTag definition dict."""
	d = {"name": name, "tagType": "AtomicTag", "valueSource": "expr",
		"dataType": dtype, "expression": expression,
		"executionMode": "Fixed Rate", "executionRate": rate}
	return d


def _mem(name, dtype, value):
	"""Build a memory AtomicTag definition dict with a static initial value."""
	return {"name": name, "tagType": "AtomicTag", "valueSource": "memory",
		"dataType": dtype, "value": value}


def _defs(ms, with_exec_mode=True):
	"""Return the nested Exchange/SymbolLibrary/Sim folder + tag definitions.

	Args:
		ms: expression text for the millisecond-of-hour counter to drive off.
		with_exec_mode: include executionMode/executionRate on each expr tag.

	Returns:
		A one-element list holding the Exchange folder, ready for
		system.tag.configure(PROV, ..., "o").
	"""
	cyc = "max({" + ROOT + "CycleMs}, 500)"
	tags = [
		_mem("CycleMs", "Int4", 4000),
		_expr("StateIndex", "Int4",
			"toInt(floor(" + ms + " / " + cyc + ")) % 5", 500),
		_expr("StateName", "String",
			"case({" + ROOT + "StateIndex}, 0,'normal', 1,'running', 2,'warning', "
			"3,'alarm', 4,'fault', 'normal')", 500),
		_expr("Level", "Float8",
			"100 - abs(100 - (toInt(floor(" + ms + " / 200)) % 201))", 500),
		_expr("Speed", "Float8",
			"round(1180 + (toInt(floor(" + ms + " / 500)) % 64) * 9.7, 1)", 500),
		_expr("Flow", "Float8",
			"round(20 + (100 - abs(100 - (toInt(floor(" + ms + " / 150)) % 201))) * 1.35, 1)", 500),
		_expr("ValveOpen", "Boolean",
			"(toInt(floor(" + ms + " / " + cyc + ")) % 2) = 1", 500),
		_expr("EsdTripped", "Boolean",
			"(toInt(floor(" + ms + " / " + cyc + ")) % 5) = 4", 500),
	]
	if not with_exec_mode:
		for t in tags:
			t.pop("executionMode", None)
			t.pop("executionRate", None)
	return [{"name": "Exchange", "tagType": "Folder", "tags": [
		{"name": "SymbolLibrary", "tagType": "Folder", "tags": [
			{"name": BASE, "tagType": "Folder", "tags": tags}
		]}
	]}]


def _bad(paths):
	"""Return True if any of the given tags is missing or not good quality."""
	try:
		qvs = system.tag.readBlocking([ROOT + p for p in paths])
	except:
		return True
	for qv in qvs:
		try:
			if not qv.quality.isGood() or qv.value is None:
				return True
		except:
			return True
	return False


PROBE = ["StateIndex", "StateName", "Level", "Speed", "Flow", "ValveOpen", "EsdTripped"]


def ensure_tags(force=False):
	"""Idempotently create the Sim tags if missing.

	Returns:
		A short status string that the bootstrap cell shows.
	"""
	if not force and not _bad(PROBE):
		return "ok"
	system.tag.configure(PROV, _defs(MS_PRIMARY, True), "o")
	if not _bad(PROBE):
		return "created:primary"
	# toMillis() or the Fixed Rate execution mode was rejected -- rebuild
	# from the getMinute/getSecond counter with no execution-mode override.
	system.tag.configure(PROV, _defs(MS_FALLBACK, False), "o")
	if not _bad(PROBE):
		return "created:fallback"
	return "created:degraded"


def rebuild():
	"""Force-recreate the Sim tags even if they already exist and look healthy."""
	return ensure_tags(True)
