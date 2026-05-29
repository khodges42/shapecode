              (                                     defparameter
             *q* '((a . b)                         (b . c) (c . a
            ) (x . x))) (                          defun q (x) (list
           'quote x)) (defun f                    (x) (list x (q x)
          :out "source" :in "text")) (defun r (n x) (if (zerop n) (f x
         ) (r (1- n) (f x)))) (defun s (x) (format nil "~s" x)) (defun
        g (n) (let ((x (r n *q*))) (list :x x :s (s x) :q (q x)))) (
       defun h (xs) (if (endp xs) '(done) (cons (g (length xs)) (h (rest
      xs))))) (defun u () (h '(a b c d e)) (r 4 *q*)) (defun v (n) (if (
      zerop n) (u) (v (1- n)))) (v 7) (g 3) (defparameter *q* '((a . b) (b
     . c) (c . a) (x . x))) (defun q (x) (list 'quote x)) (defun f (x) (
     list x (q x) :out "source" :in "text")) (defun r (n x) (if (zerop n) (
      f x) (r (1- n) (f x)))) (defun s (x) (format nil "~s" x)) (defun g (
      n) (let ((x (r n *q*))) (list :x x :s (s x) :q (q x)))) (defun h (xs
       ) (if (endp xs) '(done) (cons (g (length xs)) (h (rest xs))))) (
        defun u () (h '(a b c d e)) (r 4 *q*)) (defun v (n) (if (zerop n
          ) (u) (v (1- n)))) (v 7) (g 3) (defparameter *q* '((a . b) (
            b . c) (c . a) (x . x))) (defun q (x) (list 'quote x)) (
              defun f (x) (list x (q x) :out "source" :in "text"))
                (defun r (n x) (if (zerop n) (f x) (r (1- n) (f
                  x)))) (defun s (x) (format nil "~s" x)) (
                    defun g (n) (let ((x (r n *q*))) (list
                       :x x :s (s x) :q (q x)))) (defun h
                          (xs) (if (endp xs) '(done) (
                             cons (g (length xs)) (
