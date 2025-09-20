-- Add bidirectional linking columns to existing tables
-- Run this SQL to update your existing database

-- Add linked_student_ids array to parents table
ALTER TABLE public.parents 
ADD COLUMN IF NOT EXISTS linked_student_ids uuid[];

-- Add linked_parent_id to students table  
ALTER TABLE public.students 
ADD COLUMN IF NOT EXISTS linked_parent_id uuid;

-- Add phone_number to parents table
ALTER TABLE public.parents 
ADD COLUMN IF NOT EXISTS phone_number text;

-- Create indexes for the new columns
CREATE INDEX IF NOT EXISTS parents_linked_student_ids_idx ON public.parents USING gin (linked_student_ids);
CREATE INDEX IF NOT EXISTS students_linked_parent_id_idx ON public.students (linked_parent_id);

-- Create the bidirectional linking functions
CREATE OR REPLACE FUNCTION public.link_parent_student(p_parent_id uuid, p_student_id uuid)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
  -- Update student with linked_parent_id
  UPDATE public.students 
  SET linked_parent_id = p_parent_id
  WHERE id = p_student_id;
  
  -- Add student to parent's linked_student_ids array
  UPDATE public.parents 
  SET linked_student_ids = array_append(
    COALESCE(linked_student_ids, '{}'), 
    p_student_id
  )
  WHERE id = p_parent_id
  AND NOT (linked_student_ids @> array[p_student_id]);
END;
$$;

-- Function to unlink parent and student
CREATE OR REPLACE FUNCTION public.unlink_parent_student(p_parent_id uuid, p_student_id uuid)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
  -- Remove linked_parent_id from student
  UPDATE public.students 
  SET linked_parent_id = null
  WHERE id = p_student_id;
  
  -- Remove student from parent's linked_student_ids array
  UPDATE public.parents 
  SET linked_student_ids = array_remove(
    COALESCE(linked_student_ids, '{}'), 
    p_student_id
  )
  WHERE id = p_parent_id;
END;
$$;

-- Drop and recreate the helper view to include new columns
DROP VIEW IF EXISTS public.v_students_full;

CREATE VIEW public.v_students_full AS
SELECT
  s.id as student_id,
  s.name as student_name,
  s.dob,
  s.admission_no,
  s.linked_parent_id,
  c.class_name,
  c.section,
  p.id as parent_id,
  p.name as parent_name,
  p.contact_info,
  p.phone_number,
  p.linked_student_ids
FROM public.students s
LEFT JOIN public.classes c ON c.id = s.class_id
JOIN public.parents p ON p.id = s.parent_id;
