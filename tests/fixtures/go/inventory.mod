module example.org/app

go 1.24.0

require (
 example.org/Lib v1.2.3
 example.org/local v0.2.0 // indirect
 example.org/raw/v2 v2.1.0
)
replace (
 example.org/Lib => example.org/other v0.1.0
 example.org/Lib v1.2.3 => example.org/fork v1.1.0
 example.org/fork => example.org/unused v1.0.0
 example.org/local => ../fork
)
