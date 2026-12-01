'use client';

import { Course } from '@/lib/api';
import { fecha } from '@/lib/formato';

interface CourseCardProps {
  course: Course;
}

export default function CourseCard({ course }: CourseCardProps) {
  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      <div className="flex justify-between items-start mb-4">
        <h3 className="text-xl font-semibold text-gray-900">{course.name}</h3>
        <span className="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm">
          {course.status}
        </span>
      </div>
      
      <p className="text-gray-600 mb-4">{course.max_students} estudiantes máximo</p>
      
      <div className="flex justify-between items-center">
        <div className="text-sm text-gray-500">
          {fecha(course.start_date)}
        </div>
        <button className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 transition-colors">
          Ver Detalles
        </button>
      </div>
    </div>
  );
}
