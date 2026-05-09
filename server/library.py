import os
import hashlib

class SkillLibrary:
    def __init__(self, skills_dir="skills"):
        self.skills_dir = skills_dir
        if not os.path.exists(self.skills_dir):
            os.makedirs(self.skills_dir)

    def _get_hash(self, task_description):
        return hashlib.sha256(task_description.lower().strip().encode()).hexdigest()

    def check_library(self, task_description):
        task_hash = self._get_hash(task_description)
        skill_path = os.path.join(self.skills_dir, f"skill_{task_hash}.py")
        if os.path.exists(skill_path):
            with open(skill_path, "r") as f:
                return f.read()
        return None

    def save_skill(self, task_description, code):
        task_hash = self._get_hash(task_description)
        skill_path = os.path.join(self.skills_dir, f"skill_{task_hash}.py")
        with open(skill_path, "w") as f:
            f.write(code)
        return skill_path
