from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from typing import List
import os
import shutil
from pathlib import Path
from api.models import ProjectCreate, ProjectResponse
from api.dependencies import get_project_manager
from core.project_manager import ProjectBrowser # Import ProjectBrowser

router = APIRouter()

# Default base directory for projects
PROJECTS_ROOT = Path("SimDock_Projects").resolve()
PROJECTS_ROOT.mkdir(exist_ok=True)

@router.post("/", response_model=ProjectResponse)
def create_project(project: ProjectCreate, pm = Depends(get_project_manager)):
    """Create a new project folder."""
    try:
        # PM.create_new_project returns the path string
        # Signature: create_new_project(project_name: str, base_directory: Union[str, Path])
        path_str = pm.create_new_project(project.name, PROJECTS_ROOT)
        return ProjectResponse(
            name=project.name,
            path=path_str,
            files=[]
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[dict])
def list_projects():
    """List all available projects."""
    # Use ProjectBrowser for listing
    return ProjectBrowser.list_projects(PROJECTS_ROOT)

@router.get("/{project_name}", response_model=ProjectResponse)
def get_project(project_name: str, pm = Depends(get_project_manager)):
    """Get project details and files."""
    from api.dependencies import find_project_path
    
    found_path = find_project_path(project_name)
    if not found_path:
         raise HTTPException(status_code=404, detail="Project not found")
    
    # Load project to get details
    try:
        data = pm.load_project(found_path)
        files = [f['name'] for f in data.get('files', {}).get('receptors', [])] + \
                [f['name'] for f in data.get('files', {}).get('ligands', [])]
        
        return ProjectResponse(
            name=data['project_info']['name'],
            path=str(found_path),
            files=files
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading project: {e}")

@router.post("/{project_name}/upload")
async def upload_file(
    project_name: str, 
    file: UploadFile = File(...), 
    category: str = Query("auto", enum=["auto", "receptor", "ligand"]),
    pm = Depends(get_project_manager)
):
    """
    Upload a file to the project directory.
    Automatically converts files to PDBQT including correct charge addition.
    Use 'category'='ligand' for PDB ligands to avoid receptor processing errors.
    """
    from api.dependencies import find_project_path
    from core.file_manager import FileManager
    from fastapi import Query
    
    found_path = find_project_path(project_name)
    if not found_path:
        raise HTTPException(status_code=404, detail="Project not found")
    
    file_manager = FileManager()
    
    try:
        # Determine file extension
        ext = file.filename.lower().split('.')[-1]
        filename = file.filename
        
        # LOGIC: Determine target directory (Receptor vs Ligand)
        target_dir_name = "temp" # Default safe fallback
        
        if category == "receptor":
             target_dir_name = "receptors"
        
        elif category == "ligand":
             target_dir_name = "ligands"
             
        elif category == "auto":
             # Heuristic Logic
             if ext in ['pdb', 'pdbqt', 'ent', 'cif']:
                 # DEFAULT PDB -> Receptor (Classic behavior)
                 # BUT this is what caused the bug for ligand PDBs.
                 # We keep it as default but user MUST override for Ligand PDBs.
                 target_dir_name = "receptors"
             elif ext in ['sdf', 'mol2', 'smi']:
                 target_dir_name = "ligands"
        
        target_dir = found_path / target_dir_name
        target_dir.mkdir(parents=True, exist_ok=True)

        file_path = target_dir / filename
        
        # Save original file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Register with ProjectManager
        pm.load_project(found_path)
        
        converted_path = None
        conversion_note = "No conversion needed"
        
        # --- AUTO-PREPARATION Logic ---
        
        # 1. Ligands Processing
        if target_dir_name == "ligands":
            pm.add_ligands([file_path], copy_files=False)
            
            # Convert to PDBQT if not already
            if ext != 'pdbqt':
                print(f"Auto-preparing Ligand: {filename}")
                # prepare_ligand handles charges (Gasteiger) correctly for Vina
                converted_path = file_manager.prepare_ligand(str(file_path), str(target_dir))
                if converted_path:
                    print(f"Ligand Prepared: {Path(converted_path).name}")
                    pm.add_ligands([Path(converted_path)], copy_files=False)
                    conversion_note = "Auto-converted to PDBQT (Ligand mode)"

        # 2. Receptors Processing
        elif target_dir_name == "receptors":
            pm.add_receptor(file_path, copy_file=False)
            
            # Convert to PDBQT if not already
            if ext != 'pdbqt':
                 print(f"Auto-preparing Receptor: {filename}")
                 # prepare_receptor handles cleanup/polar-h for Vina
                 converted_path = file_manager.prepare_receptor(str(file_path), str(target_dir))
                 if converted_path:
                     print(f"Receptor Prepared: {Path(converted_path).name}")
                     pm.add_receptor(Path(converted_path), copy_file=False)
                     conversion_note = "Auto-converted to PDBQT (Receptor mode)"
        
        return {
            "filename": filename, 
            "status": "uploaded", 
            "path": str(file_path),
            "target_folder": target_dir_name,
            "converted_file": str(Path(converted_path).name) if converted_path else None,
            "note": conversion_note
        }

    except Exception as e:
        print(f"Upload Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_name}/history")
def get_project_history(project_name: str, pm = Depends(get_project_manager)):
    """Get docking history from project database."""
    from api.dependencies import find_project_path
    
    found_path = find_project_path(project_name)
    if not found_path:
         raise HTTPException(status_code=404, detail="Project not found")

    try:
        data = pm.load_project(found_path)
        # Return the docking_sessions list directly from project.json data
        return data.get('docking_sessions', [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading history: {e}")
