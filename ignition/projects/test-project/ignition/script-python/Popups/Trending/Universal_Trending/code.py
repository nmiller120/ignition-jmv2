def treeItemsFromDataset(ds, pathCol="Path", labelCol="Label"):
	"""
	Convert a dataset of (Path, Label) rows into a Vision Tree View items dataset.
	The part of Path before the last "/" sets the parent folder(s), and Label is
	the node text. Each folder node is added once, in the order it first appears.

	Example row: "Pumps/ASP0_PP030101", "ASP0_PP030101"
		-> folder node "Pumps", with child node "ASP0_PP030101"

	Args:
		ds (Dataset): Source dataset with path and label columns.
		pathCol (str): Name of the path column.
		labelCol (str): Name of the label column.

	Returns:
		Dataset: Ready to assign to the Tree View's items property.
	"""
	from java.lang import String
	from com.inductiveautomation.ignition.common.util import DatasetBuilder

	cols = ["path", "text", "icon", "background", "foreground", "tooltip", "border",
	        "selectedText", "selectedIcon", "selectedBackground",
	        "selectedForeground", "selectedTooltip", "selectedBorder"]
	builder = DatasetBuilder.newBuilder().colNames(cols).colTypes([String] * len(cols))

	def addRow(parentPath, text, tooltip):
		builder.addRow([
			parentPath, text, "default",
			"color(255,255,255,255)", "color(0,0,0,255)", tooltip, "",
			text, "default",
			"color(71,169,230,255)", "color(255,255,255,255)", tooltip, "",
		])

	addedFolders = set()

	def ensureFolders(folderPath):
		"""Add a node for each folder level (e.g. "A", then "A/B") if not added yet."""
		if not folderPath:
			return
		parts = folderPath.split("/")
		for i in range(len(parts)):
			full = "/".join(parts[:i + 1])
			if full.lower() not in addedFolders:
				addedFolders.add(full.lower())
				addRow("/".join(parts[:i]), parts[i], full)

	if ds is None:
		return builder.build()

	for r in range(ds.getRowCount()):
		path = ds.getValueAt(r, pathCol)
		if path is None or not str(path).strip():
			continue
		path = str(path).strip().strip("/")

		folder, _, lastPart = path.rpartition("/")
		label = ds.getValueAt(r, labelCol)
		label = str(label).strip() if label is not None and str(label).strip() else lastPart
		label = label.replace("/", " > ")   # a "/" in Text would split the node

		ensureFolders(folder)
		addRow(folder, label, path)

	return builder.build()