import bpy;

# Get the selected objects
selected_objects = bpy.context.selected_objects;

for obj in selected_objects:
    if hasattr(obj, "data") and hasattr(obj.data, "materials"):
        for mat in obj.data.materials:
            if mat is not None and mat.use_nodes:
                nodes = mat.node_tree.nodes;
                
                # Identify nodes to remove first
                to_remove = [];
                
                for node in nodes:
                    # Skip the main output node
                    if node.type == 'OUTPUT_MATERIAL':
                        continue;
                    
                    # Check if any output socket has links
                    has_outgoing_links = False;
                    for output in node.outputs:
                        if len(output.links) > 0:
                            has_outgoing_links = True;
                            break;
                    
                    # If it has no outgoing links, mark it for deletion
                    if not has_outgoing_links:
                        to_remove.append(node);
                
                # Now perform the actual deletion
                for node in to_remove:
                    try:
                        nodes.remove(node);
                        print(f"Removed unused node '{node.name}' from material '{mat.name}';");
                    except ReferenceError:
                        # This catch prevents the script from crashing if a node was already removed
                        print(f"Node already removed or invalid: {mat.name};");