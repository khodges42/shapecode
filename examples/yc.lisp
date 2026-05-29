(lambda
 (f)
 ((lambda
   (x)
   (funcall
    f
    (lambda
      (&rest args)
      (apply
       (funcall x x)
       args))))
  (lambda
    (x)
    (funcall
      f
      (lambda
        (&rest args)
        (apply
          (funcall x x)
          args)))))