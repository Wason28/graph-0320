export interface ProjectCardProps {
  projectId?: string;
  projectName?: string;
  description?: string;
  themeColor: string;
}

export function ProjectCard({ projectId, projectName, description, themeColor }: ProjectCardProps) {
  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="rounded-xl shadow-xl mt-6 mb-4 max-w-md w-full"
    >
      <div className="bg-white/20 p-4 w-full rounded-xl">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xl font-bold text-white">
            {projectName || "未命名项目"}
          </h3>
          <span className="text-white/70 text-sm">#{projectId}</span>
        </div>
        
        <p className="text-white/90 mb-4">
          {description || "暂无描述"}
        </p>
        
        <div className="flex gap-2">
          <button className="px-4 py-2 bg-white/20 hover:bg-white/30 rounded-lg text-white text-sm transition-all">
            查看详情
          </button>
          <button className="px-4 py-2 bg-white/20 hover:bg-white/30 rounded-lg text-white text-sm transition-all">
            编辑项目
          </button>
        </div>
      </div>
    </div>
  );
}
