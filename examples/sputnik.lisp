(defparameter *frequency* 1957)

(defun transmission ()
  (format t "~&[carrier=~a] SIGNAL DETECTED~%" *frequency*)
  (format t "origin=unknown~%")
  (format t "status=broadcasting~%"))

(defun beacon ()
  (loop
    (transmission)
    (sleep 1)))

(beacon)