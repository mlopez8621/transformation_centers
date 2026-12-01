'use client';

import { Program } from '@/lib/api';

interface ProgramCardProps {
  program: Program;
}

export default function ProgramCard({ program }: ProgramCardProps) {
  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      <div className="flex justify-between items-start mb-4">
        <h3 className="text-xl font-semibold text-gray-900">{program.name}</h3>
        <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">
          {program.duration_hours} horas
        </span>
      </div>
      
      <p className="text-gray-600 mb-4">{program.description}</p>
      
      <div className="flex justify-between items-center">
        <div className="text-2xl font-bold text-green-600">
          {program.program_type}
        </div>
        <button className="bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 transition-colors">
          Inscribirse
        </button>
      </div>
    </div>
  );
}
