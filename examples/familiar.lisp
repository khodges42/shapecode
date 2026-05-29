(defparameter *thoughts*
  '("lisp"
    "recursion"
    "lambda"
    "macros"
    "strange loops"
    "cats"))

(defun familiar ()
  (let ((thought
         (nth (random (length *thoughts*))
              *thoughts*)))
    (format t "~a~%" thought)
    (familiar)))

(familiar)