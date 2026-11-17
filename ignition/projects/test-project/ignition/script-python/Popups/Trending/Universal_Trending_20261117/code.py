def getHistoricalTags(rootPath, chunkSize=500):
	"""
	Recursively browse all tags under rootPath and return the full paths
	of every atomic tag that has history enabled.

	Args:
		rootPath (str): Starting path, e.g. "[default]Area1" or "[default]"
		chunkSize (int): Number of tag properties to read per readBlocking call.

	Returns:
		list[str]: Full tag paths with historyEnabled == True.
	"""
	atomicPaths = []

	def _browse(path):
		results = system.tag.browse(path)
		for node in results.getResults():
			fullPath = str(node['fullPath'])
			tagType = str(node['tagType'])

			if tagType == 'AtomicTag':
				atomicPaths.append(fullPath)

			# Folders, UDT instances, etc.
			if node['hasChildren'] and tagType != 'AtomicTag':
				_browse(fullPath)

	_browse(rootPath)

	historicalTags = []
	for i in range(0, len(atomicPaths), chunkSize):
		chunk = atomicPaths[i:i + chunkSize]
		qvs = system.tag.readBlocking([p + ".historyEnabled" for p in chunk])
		for path, qv in zip(chunk, qvs):
			if qv.quality.isGood() and qv.value:
				historicalTags.append(path)

	return historicalTags
	

def toHistoricalPath(tagPath, histProvider, gatewayName):
	"""
	Convert "[default]Folder/Tag" into the qualified historical path
	format used by the Easy Chart, e.g.:
	histprov:MyDB:/drv:MyGateway:default:/tag:Folder/Tag
	"""
	tagPath = str(tagPath)
	tagProvider, path = tagPath[1:].split("]", 1)
	return "histprov:%s:/drv:%s:%s:/tag:%s" % (histProvider, gatewayName, tagProvider, path)


def _uniquePenNames(tagPaths):
	"""
	Return a pen name for each tag path, all unique. Uses just the tag name
	when possible. When names clash, adds parent folders until they differ.
	For example, two "Temp" tags become "Line1/Temp" and "Line2/Temp".
	"""
	parts = [str(p).split("]", 1)[-1].split("/") for p in tagPaths]
	n = len(parts)
	if n == 0:
		return []

	depth = [1] * n
	while True:
		names = ["/".join(parts[i][-depth[i]:]) for i in range(n)]
		counts = {}
		for nm in names:
			counts[nm] = counts.get(nm, 0) + 1
		clashes = [i for i in range(n) if counts[names[i]] > 1 and depth[i] < len(parts[i])]
		if not clashes:
			break
		for i in clashes:
			depth[i] += 1

	# Fallback for identical paths (e.g. same path in different tag providers)
	used = set()
	result = []
	for nm in names:
		candidate, k = nm, 2
		while candidate in used:
			candidate = "%s (%d)" % (nm, k)
			k += 1
		used.add(candidate)
		result.append(candidate)
	return result


def _uniquePenColors(count):
	"""
	Return a list of distinct java.awt.Color objects. Hues are spaced by the
	golden ratio so neighboring pens look clearly different. Saturation and
	brightness vary so colors still stand out when there are many pens.
	"""
	from java.awt import Color

	golden = 0.618033988749895
	sats = [0.90, 0.70, 1.00]
	brights = [0.85, 0.60, 0.45]   # avoids washed-out colors on a white plot

	colors, used = [], set()
	h, attempt = 0.0, 0
	while len(colors) < count:
		h = (h + golden) % 1.0
		s = sats[(attempt // 10) % len(sats)]
		b = brights[(attempt // 30) % len(brights)]
		attempt += 1
		c = Color.getHSBColor(h, s, b)
		if c.getRGB() not in used:
			used.add(c.getRGB())
			colors.append(c)
	return colors


def buildTagPens(tagPaths, histProvider, gatewayName, groupName=""):
	"""
	Build an Easy Chart Tag Pens dataset with one pen per tag path.
	Every pen gets a unique name and a unique color.

	Args:
		tagPaths (list[str]): Full tag paths, e.g. from getHistoricalTags().
		histProvider (str): Historian provider name.
		gatewayName (str): Gateway system name.
		groupName (str): Optional pen group name.

	Returns:
		Dataset: Ready to assign to the chart's tagPens property.
	"""
	from java.awt import Color
	from java.lang import String, Integer, Boolean, Float
	from com.inductiveautomation.ignition.common.util import DatasetBuilder

	columns = [
		("NAME",               String),
		("TAG_PATH",           String),
		("AGGREGATION_MODE",   String),
		("AXIS",               String),
		("SUBPLOT",            Integer),
		("ENABLED",            Boolean),
		("COLOR",              Color),
		("DASH_PATTERN",       String),
		("RENDER_STYLE",       Integer),
		("LINE_WEIGHT",        Float),
		("SHAPE",              Integer),
		("FILL_SHAPE",         Boolean),
		("LABELS",             Boolean),
		("GROUP_NAME",         String),
		("DIGITAL",            Boolean),
		("OVERRIDE_AUTOCOLOR", Boolean),
		("HIDDEN",             Boolean),
		("USER_SELECTABLE",    Boolean),
		("SORT_ORDER",         Integer),
		("USER_REMOVABLE",     Boolean),
	]

	builder = DatasetBuilder.newBuilder() \
		.colNames([c[0] for c in columns]) \
		.colTypes([c[1] for c in columns])

	tagPaths = list(tagPaths)
	names = _uniquePenNames(tagPaths)
	colors = _uniquePenColors(len(tagPaths))

	for i, tagPath in enumerate(tagPaths):
		builder.addRow([
			names[i],                                                # NAME (unique)
			toHistoricalPath(tagPath, histProvider, gatewayName),    # TAG_PATH
			"MinMax",                                                # AGGREGATION_MODE
			"Default Axis",                                          # AXIS
			1,                                                       # SUBPLOT
			True,                                                    # ENABLED
			colors[i],                                               # COLOR (unique)
			"",                                                      # DASH_PATTERN
			1,                                                       # RENDER_STYLE
			Float(1.0),                                              # LINE_WEIGHT
			0,                                                       # SHAPE
			True,                                                    # FILL_SHAPE
			False,                                                   # LABELS
			groupName,                                               # GROUP_NAME
			False,                                                   # DIGITAL
			True,                                                    # OVERRIDE_AUTOCOLOR
			False,                                                   # HIDDEN
			True,                                                    # USER_SELECTABLE
			i,                                                       # SORT_ORDER
			True,                                                    # USER_REMOVABLE
		])

	return builder.build()


def tagPensFromRoot(rootPath, histProvider = "IgnitionHistorian", gatewayName = None, groupName=""):
	"""Browse rootPath for historical tags and return a Tag Pens dataset."""
	if gatewayName is None:
		gatewayName = system.tag.readBlocking(["[System]Gateway/SystemName"])[0].value
	
	if rootPath is None or rootPath == "":
		histTags = []
	else:
		histTags = getHistoricalTags(rootPath)

	return buildTagPens(histTags, histProvider, gatewayName, groupName)
	
def _toPathList(paths):
	"""Accept a list, a dataset (first column), or a comma/newline-separated string."""
	if paths is None:
		return []
	if hasattr(paths, "getRowCount"):
		items = [paths.getValueAt(r, 0) for r in range(paths.getRowCount())]
	elif isinstance(paths, basestring):
		items = paths.replace("\n", ",").split(",")
	else:
		items = list(paths)
	return [str(p).strip() for p in items if p is not None and str(p).strip()]


def _relativePath(tagPath, rootPath):
	"""Return tagPath relative to rootPath, e.g. 'Area1/Temp'."""
	tagPath, rootPath = str(tagPath), str(rootPath).rstrip("/")
	if tagPath.lower().startswith(rootPath.lower()):
		return tagPath[len(rootPath):].lstrip("/")
	return tagPath.split("]", 1)[-1]


def treeItemsFromPaths(rootPaths):
	"""
	Build a Vision Tree View items dataset with one top-level node per
	element in rootPaths. Tags are not browsed.

	Args:
		rootPaths: List of tag paths, a dataset (first column used), or a
			comma/newline-separated string, e.g. "[default]Plant/Line1,[default]Plant/Line2".

	Returns:
		Dataset: Ready to assign to the Tree View's items property.
	"""
	from java.lang import String
	from com.inductiveautomation.ignition.common.util import DatasetBuilder

	cols = ["Path", "Text", "Icon", "Background", "Foreground", "Tooltip", "Border",
	        "Selected Text", "Selected Icon", "Selected Background",
	        "Selected Foreground", "Selected Tooltip", "Selected Border"]
	builder = DatasetBuilder.newBuilder().colNames(cols).colTypes([String] * len(cols))

	usedLabels = set()
	for rootPath in _toPathList(rootPaths):
		# Label: last folder of the path, or the provider name for "[default]"
		inner = rootPath.split("]", 1)[-1].strip("/")
		base = inner.split("/")[-1] if inner else rootPath.strip("[]").split("]")[0]
		label, k = base, 2
		while label in usedLabels:
			label = "%s (%d)" % (base, k)
			k += 1
		usedLabels.add(label)

		builder.addRow([
			"", label, "default",
			"color(255,255,255,255)", "color(0,0,0,255)", rootPath, "",
			label, "default",
			"color(250,214,138,255)", "color(0,0,0,255)", rootPath, "",
		])

	return builder.build()