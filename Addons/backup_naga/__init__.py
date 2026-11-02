import bpy;
import datetime;
from bpy.types import Panel, Operator;
from bpy.props import StringProperty;
from bpy.utils import register_class, unregister_class;

bl_info = {
	"name": "BackUp Naga",
	"description": "A professional versioning tool for scene objects with hierarchy support.",
	"author": "NagaX_Jsvh",
	"version": (1, 1, 0),
	"blender": (5, 0, 0),
	"location": "View3D > Sidebar > BU Naga",
	"warning": "",
	"doc_url": "",
	"category": "Object",
};

def getOrCreateCollection(collectionName, excludeFromView=True):
	"""Logic to fetch or generate a hidden collection""";
	targetCollection = bpy.data.collections.get(collectionName);
	
	if targetCollection is None:
		targetCollection = bpy.data.collections.new(collectionName);
		bpy.context.scene.collection.children.link(targetCollection);
	
	layerCollection = bpy.context.view_layer.layer_collection.children.get(collectionName);
	if layerCollection:
		layerCollection.exclude = excludeFromView;
	
	return targetCollection;

class MY_OT_BackupObjects(Operator):
	"""Duplicates selection and all children to the BU collection""";
	bl_idname = "wm.backup_objects";
	bl_label = "Backup Selected Objects";
	bl_options = {'REGISTER', 'UNDO'};

	def duplicateWithChildren(self, sourceObj, targetCollection, timestamp, parentObj=None):
		"""Recursive function to duplicate objects and their children""";
		# Duplicate the object and its data
		newData = sourceObj.data.copy() if sourceObj.data else None;
		newObj = sourceObj.copy();
		newObj.data = newData;
		
		# Set naming convention
		newObj.name = f"{sourceObj.name}_BU_{timestamp}";
		
		# Link to BU collection
		targetCollection.objects.link(newObj);
		
		# Maintain hierarchy
		if parentObj:
			newObj.parent = parentObj;

		# Recurse for each child
		for child in sourceObj.children:
			self.duplicateWithChildren(child, targetCollection, timestamp, newObj);
			
		return newObj;

	def execute(self, context):
		selectedObjects = [obj for obj in context.selected_objects if obj.parent is None or not obj.parent.select_get()];
		
		if not selectedObjects:
			self.report({'WARNING'}, "Nothing selected (or only children selected).");
			return {'CANCELLED'};

		buCollection = getOrCreateCollection("BU");
		currentTime = datetime.datetime.now().strftime("%Y%m%d_%H%M%S");

		for currentObj in selectedObjects:
			self.duplicateWithChildren(currentObj, buCollection, currentTime);

		self.report({'INFO'}, f"Backup complete for {len(selectedObjects)} hierarchies.");
		return {'FINISHED'};

class MY_OT_RestoreObject(Operator):
	"""Moves active to DEL and restores the chosen backup hierarchy""";
	bl_idname = "wm.restore_object";
	bl_label = "Confirm Restore";
	bl_options = {'REGISTER', 'UNDO'};
	
	backupName: StringProperty();

	def moveHierarchyToDel(self, targetObj, delCollection, timestamp):
		"""Recursively move hierarchy to DEL collection""";
		originalName = targetObj.name;
		targetObj.name = f"{originalName}_deleted_{timestamp}";
		
		# Handle collection swapping
		for parentColl in list(targetObj.users_collection):
			parentColl.objects.unlink(targetObj);
		delCollection.objects.link(targetObj);
		
		for child in targetObj.children:
			self.moveHierarchyToDel(child, delCollection, timestamp);

	def restoreHierarchy(self, backupObj, targetCollection):
		"""Recursively restore names and move to target collection""";
		cleanName = backupObj.name.split("_BU_")[0];
		backupObj.name = cleanName;
		
		for parentColl in list(backupObj.users_collection):
			parentColl.objects.unlink(backupObj);
		targetCollection.objects.link(backupObj);
		
		for child in backupObj.children:
			self.restoreHierarchy(child, targetCollection);

	def execute(self, context):
		activeObj = context.active_object;
		backupObj = bpy.data.objects.get(self.backupName);
		
		if not activeObj or not backupObj:
			return {'CANCELLED'};

		delCollection = getOrCreateCollection("DEL");
		currentTime = datetime.datetime.now().strftime("%Y%m%d_%H%M%S");
		
		currentParents = activeObj.users_collection;
		targetColl = currentParents[0] if currentParents else context.scene.collection;

		# Move Active and its children to DEL
		self.moveHierarchyToDel(activeObj, delCollection, currentTime);

		# Restore Backup and its children
		self.restoreHierarchy(backupObj, targetColl);
		
		context.view_layer.objects.active = backupObj;
		backupObj.select_set(True);

		return {'FINISHED'};

class MY_PT_MainPanel(Panel):
	bl_label = "Backup Management";
	bl_idname = "MY_PT_MainPanel";
	bl_space_type = 'VIEW_3D';
	bl_region_type = 'UI';
	bl_category = "BU Naga";

	def draw(self, context):
		layoutContainer = self.layout;
		activeObj = context.active_object;
		
		topBox = layoutContainer.box();
		topBox.operator("wm.backup_objects", text="Backup Selected", icon='FILE_BACKUP');

		if activeObj:
			layoutContainer.separator();
			bottomBox = layoutContainer.box();
			bottomBox.label(text=f"History: {activeObj.name}", icon='TIME');
			
			buCollection = bpy.data.collections.get("BU");
			if buCollection:
				prefixMatch = f"{activeObj.name}_BU_";
				backupsFound = [o for o in buCollection.objects if o.name.startswith(prefixMatch) and o.parent is None];
				backupsFound.sort(key=lambda x: x.name, reverse=True);

				for backupItem in backupsFound:
					rawTimestamp = backupItem.name.split("_BU_")[-1];
					try:
						parsedDate = datetime.datetime.strptime(rawTimestamp, "%Y%m%d_%H%M%S");
						readableDate = parsedDate.strftime("%b %d, %Y - %H:%M:%S");
					except ValueError:
						readableDate = rawTimestamp;

					rowLayout = bottomBox.row();
					restoreOp = rowLayout.operator("wm.restore_object", text=readableDate, icon='RECOVER_LAST');
					restoreOp.backupName = backupItem.name;
			else:
				bottomBox.label(text="No backups found in 'BU'.");

classesToRegister = (
	MY_OT_BackupObjects,
	MY_OT_RestoreObject,
	MY_PT_MainPanel,
);

def register():
	for cls in classesToRegister:
		bpy.utils.register_class(cls);

def unregister():
	for cls in reversed(classesToRegister):
		bpy.utils.unregister_class(cls);

if __name__ == "__main__":
	register();